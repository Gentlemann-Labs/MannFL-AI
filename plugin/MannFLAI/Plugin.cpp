#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif
#include <juce_audio_utils/juce_audio_utils.h>
#include <juce_gui_extra/juce_gui_extra.h>
#include "AudioFifo.h"
#include <array>
#include <atomic>
#include <cstring>
#include <cmath>
#include <cstdint>
#include <string>

// The JUCE UDP socket runs on a worker. The real-time thread only copies audio
// into a bounded preallocated FIFO; full queues discard new frames.
class LocalAudioTransport final : private juce::Thread {
public:
    explicit LocalAudioTransport(AudioFifo& f) : juce::Thread("MannFL audio sender"), fifo(f),
        source(static_cast<std::uint32_t>(juce::Random::getSystemRandom().nextInt())) { startThread(); }
    ~LocalAudioTransport() override { stopThread(2000); }
    static_assert(std::atomic<bool>::is_always_lock_free, "Boolean atomics must be lock free");
    std::atomic<bool> enabled{false};
    std::uint32_t getSource() const noexcept { return source; }
    void setRate(double rate) noexcept {
        auto valid = std::isfinite(rate) && rate >= 8000 && rate <= 192000;
        sampleRate.store(valid ? static_cast<std::uint32_t>(rate) : 0, std::memory_order_relaxed);
        epoch.fetch_add(1, std::memory_order_release);
    }
    bool ready() const noexcept {
        return enabled.load(std::memory_order_acquire)
            && epoch.load(std::memory_order_acquire) == acknowledged.load(std::memory_order_acquire)
            && sampleRate.load(std::memory_order_relaxed) != 0;
    }
private:
    static void le16(std::uint8_t* p, std::uint16_t n) noexcept { p[0] = std::uint8_t(n); p[1] = std::uint8_t(n >> 8); }
    static void le32(std::uint8_t* p, std::uint32_t n) noexcept { for (unsigned i=0; i<4; ++i) p[i] = std::uint8_t(n >> (8*i)); }
    void run() override {
        juce::DatagramSocket socket;
        constexpr std::size_t count = 256;
        std::array<AudioFifo::Frame, count> frames{};
        std::array<std::uint8_t, 24 + count * 8> packet{};
        packet[0]='M'; packet[1]='F'; packet[2]='A'; packet[3]='T';
        packet[4]=1; packet[5]=2; le16(packet.data()+6, count);
        std::uint32_t sequence = 0, lastEpoch = 0, packetRate = 0;
        while (!threadShouldExit()) {
            const auto currentEpoch = epoch.load(std::memory_order_acquire);
            if (currentEpoch != lastEpoch) {
                fifo.discard();
                packetRate = sampleRate.load(std::memory_order_relaxed);
                lastEpoch = currentEpoch;
                acknowledged.store(currentEpoch, std::memory_order_release);
            }
            if (!enabled.load(std::memory_order_acquire)) { fifo.discard(); wait(10); continue; }
            if (!fifo.pop(frames.data(), count)) { wait(10); continue; }
            le32(packet.data()+8, packetRate);
            le32(packet.data()+12, source);
            le32(packet.data()+16, sequence++);
            le32(packet.data()+20, fifo.droppedFrames());
            for (std::size_t i = 0; i < count; ++i) {
                // Explicit byte order rather than relying on structure padding.
                std::uint32_t l, r;
                std::memcpy(&l, &frames[i].left, 4); std::memcpy(&r, &frames[i].right, 4);
                le32(packet.data()+24+i*8, l); le32(packet.data()+28+i*8, r);
            }
            socket.write("127.0.0.1", 8766, packet.data(), int(packet.size()));
        }
    }
    AudioFifo& fifo;
    const std::uint32_t source;
    std::atomic<std::uint32_t> sampleRate{0}, epoch{0}, acknowledged{0};
};

class MannFLProcessor final : public juce::AudioProcessor
{
public:
    MannFLProcessor() : AudioProcessor(BusesProperties()
        .withInput("Input", juce::AudioChannelSet::stereo(), true)
        .withOutput("Output", juce::AudioChannelSet::stereo(), true)) {}
    const juce::String getName() const override { return "MannFL AI"; }
    void prepareToPlay(double rate, int) override {
        transport.setRate(rate);
    }
    void releaseResources() override {}
    bool isBusesLayoutSupported(const BusesLayout& l) const override {
        return l.getMainInputChannelSet() == l.getMainOutputChannelSet()
            && (l.getMainOutputChannelSet() == juce::AudioChannelSet::stereo()
                || l.getMainOutputChannelSet() == juce::AudioChannelSet::mono());
    }
    void processBlock(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&) override {
        juce::ScopedNoDenormals guard;
        if (transport.ready() && getTotalNumInputChannels() > 0 && buffer.getNumSamples() > 0) {
            auto* left = buffer.getReadPointer(0);
            auto* right = buffer.getReadPointer(getTotalNumInputChannels() > 1 ? 1 : 0);
            fifo.push(left, right, static_cast<std::uint32_t>(buffer.getNumSamples()));
        }
        for (int i = getTotalNumInputChannels(); i < getTotalNumOutputChannels(); ++i)
            buffer.clear(i, 0, buffer.getNumSamples());
    }
    bool hasEditor() const override { return true; }
    juce::AudioProcessorEditor* createEditor() override;
    bool acceptsMidi() const override { return false; }
    bool producesMidi() const override { return false; }
    bool isMidiEffect() const override { return false; }
    double getTailLengthSeconds() const override { return 0.0; }
    int getNumPrograms() override { return 1; }
    int getCurrentProgram() override { return 0; }
    void setCurrentProgram(int) override {}
    const juce::String getProgramName(int) override { return {}; }
    void changeProgramName(int, const juce::String&) override {}
    void getStateInformation(juce::MemoryBlock&) override {}
    void setStateInformation(const void*, int) override {}
    std::uint32_t getSourceId() const noexcept { return transport.getSource(); }
    bool isCaptureEnabled() const noexcept { return transport.enabled.load(std::memory_order_acquire); }
    void setCaptureEnabled(bool enabled) noexcept { transport.enabled.store(enabled, std::memory_order_release); }
private:
    AudioFifo fifo;
    LocalAudioTransport transport{fifo};
};

// Launch only from the user-local installation, never via a shell or PATH.
// This thread never touches the host's real-time audio callback.
class CompanionStartup final : public juce::Thread {
public:
    enum State { starting, ready, missing, portBusy, launchFailed, timedOut };
    CompanionStartup() : juce::Thread("MannFL companion startup") {}
    ~CompanionStartup() override { stopThread(3000); }
    std::atomic<int> state{starting};
    void begin() {
        if (!isThreadRunning()) {
            state.store(starting, std::memory_order_release);
            if (!startThread()) state.store(launchFailed, std::memory_order_release);
        }
    }
private:
    bool healthIsMannFL() {
        auto options = juce::URL::InputStreamOptions(juce::URL::ParameterHandling::inAddress)
                           .withConnectionTimeoutMs(500);
        auto stream = juce::URL("http://127.0.0.1:8765/health").createInputStream(options);
        if (!stream) return false;
        char buffer[8193]{};
        int used = 0;
        while (used < 8192 && !threadShouldExit()) {
            const auto bytes = stream->read(buffer + used, 8192 - used);
            if (bytes <= 0) break;
            used += bytes;
            auto value = juce::JSON::parse(juce::String::fromUTF8(buffer, used));
            auto* object = value.getDynamicObject();
            if (object != nullptr)
                return object->getProperty("application").toString() == "MannFL AI"
                       && object->getProperty("status").toString() == "ok";
        }
        return false;
    }
    bool portInUse() {
        juce::StreamingSocket socket;
        return socket.connect("127.0.0.1", 8765, 250);
    }
    void run() override {
#if JUCE_WINDOWS
        // The named mutex covers the readiness check and launch across plugin
        // instances (including instances hosted in different processes).
        HANDLE mutex = CreateMutexW(nullptr, FALSE, L"Local\\MannFLAI_Bridge_Launch");
        if (mutex == nullptr) { state.store(launchFailed); return; }
        bool acquired = false;
        for (int i=0; i<450 && !threadShouldExit(); ++i) {
            DWORD result = WaitForSingleObject(mutex, 100);
            if (result == WAIT_OBJECT_0 || result == WAIT_ABANDONED) { acquired = true; break; }
            if (result != WAIT_TIMEOUT) break;
        }
        if (!acquired) { CloseHandle(mutex); if (!threadShouldExit()) state.store(timedOut); return; }
        auto finish = [&](State result) { ReleaseMutex(mutex); CloseHandle(mutex); state.store(result, std::memory_order_release); };
        if (threadShouldExit()) { finish(timedOut); return; }
        if (healthIsMannFL()) { finish(ready); return; }
        if (portInUse()) { finish(portBusy); return; }
        const auto local = juce::SystemStats::getEnvironmentVariable("LOCALAPPDATA", {});
        if (local.isEmpty()) { finish(missing); return; }
        const auto exe = juce::File(local).getChildFile("MannFLAI").getChildFile("Companion").getChildFile("MannFLAI-Bridge.exe");
        if (!exe.existsAsFile()) { finish(missing); return; }
        const std::wstring executable(exe.getFullPathName().toWideCharPointer());
        std::wstring command = L"\"" + executable + L"\" --managed-by-plugin";
        STARTUPINFOW si{}; si.cb = sizeof(si);
        PROCESS_INFORMATION pi{};
        if (!CreateProcessW(executable.c_str(), command.data(), nullptr, nullptr, FALSE,
                            CREATE_NO_WINDOW, nullptr, nullptr, &si, &pi)) {
            finish(launchFailed); return;
        }
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess); // Companion intentionally outlives any single VST instance.
        const auto started = juce::Time::getMillisecondCounter();
        while (!threadShouldExit() && juce::Time::getMillisecondCounter() - started < 45000u) {
            if (healthIsMannFL()) { finish(ready); return; }
            wait(200);
        }
        finish(timedOut);
#else
        state.store(missing, std::memory_order_release);
#endif
    }
};

class MannFLEditor final : public juce::AudioProcessorEditor, private juce::Timer
{
public:
    explicit MannFLEditor(MannFLProcessor& processor)
        : AudioProcessorEditor(&processor), processorRef(processor), browser(
            juce::WebBrowserComponent::Options{}
                .withBackend(juce::WebBrowserComponent::Options::Backend::webview2)
                .withWinWebView2Options(juce::WebBrowserComponent::Options::WinWebView2{}
                    .withUserDataFolder(juce::File::getSpecialLocation(juce::File::tempDirectory)
                        .getChildFile("MannFLAI-WebView2")))) {
        addAndMakeVisible(browser);
        addAndMakeVisible(reload);
        addAndMakeVisible(capture);
        capture.setClickingTogglesState(true);
        capture.setToggleState(processorRef.isCaptureEnabled(), juce::dontSendNotification);
        capture.setButtonText("Listen");
        capture.setTooltip("Enable local listening to this mixer insert while FL processes audio.");
        addAndMakeVisible(sourceLabel);
        sourceLabel.setText("ID " + juce::String::toHexString(static_cast<juce::int64>(processorRef.getSourceId())).paddedLeft('0', 8), juce::dontSendNotification);
        sourceLabel.setJustificationType(juce::Justification::centred);
        capture.onClick = [this] { processorRef.setCaptureEnabled(capture.getToggleState()); };
        // Match the dashboard's subdued FL-inspired palette.
        for (auto* button : {&capture, &reload}) {
            button->setColour(juce::TextButton::buttonColourId, juce::Colour(0xff414744));
            button->setColour(juce::TextButton::buttonOnColourId, juce::Colour(0xff91633f));
            button->setColour(juce::TextButton::textColourOffId, juce::Colour(0xffe7e6df));
            button->setColour(juce::TextButton::textColourOnId, juce::Colours::white);
        }
        sourceLabel.setColour(juce::Label::textColourId, juce::Colour(0xffb6bdb3));
        sourceLabel.setFont(juce::Font(11.0f));
        sourceLabel.setTooltip("Match this ID with the mixer source in MannFL AI.");
        addAndMakeVisible(startupStatus);
        startupStatus.setText("Starting MannFL AI...", juce::dontSendNotification);
        reload.setButtonText("Retry");
        reload.onClick = [this] {
            startupStatus.setText("Starting MannFL AI...", juce::dontSendNotification);
            startupStatus.setVisible(true);
            resized();
            startup.begin();
            startTimer(250);
        };
        setResizable(true, true);
        setResizeLimits(360, 480, 1400, 1200);
        setSize(470, 760);
        startup.begin();
        startTimer(250);
    }
    ~MannFLEditor() override { processorRef.setCaptureEnabled(false); }
    void paint(juce::Graphics& g) override { g.fillAll(juce::Colour(0xff323735)); }
    void resized() override {
        auto area = getLocalBounds();
        auto top = area.removeFromTop(32).reduced(5, 3);
        reload.setBounds(top.removeFromRight(70));
        capture.setBounds(top.removeFromLeft(84));
        sourceLabel.setBounds(top.reduced(4, 0));
        if (startupStatus.isVisible()) startupStatus.setBounds(area.removeFromTop(28));
        browser.setBounds(area);
    }
private:
    void timerCallback() override {
        switch (startup.state.load(std::memory_order_acquire)) {
            case CompanionStartup::starting: return;
            case CompanionStartup::ready:
                stopTimer(); startupStatus.setVisible(false); resized();
                reload.setButtonText("Reload"); browser.goToURL("http://127.0.0.1:8765/"); return;
            case CompanionStartup::missing: startupStatus.setText("Companion not installed. Reinstall MannFL AI.", juce::dontSendNotification); break;
            case CompanionStartup::portBusy: startupStatus.setText("Port 8765 is occupied by another application.", juce::dontSendNotification); break;
            case CompanionStartup::launchFailed: startupStatus.setText("Could not start MannFL AI. Try reinstalling.", juce::dontSendNotification); break;
            default: startupStatus.setText("MannFL AI did not start in time. Select Retry.", juce::dontSendNotification); break;
        }
        stopTimer();
    }
    MannFLProcessor& processorRef;
    CompanionStartup startup;
    juce::WebBrowserComponent browser;
    juce::TextButton reload;
    juce::TextButton capture;
    juce::Label sourceLabel;
    juce::Label startupStatus;
};

juce::AudioProcessorEditor* MannFLProcessor::createEditor() { return new MannFLEditor(*this); }
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new MannFLProcessor(); }
