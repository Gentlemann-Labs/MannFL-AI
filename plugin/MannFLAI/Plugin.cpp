#include <juce_audio_utils/juce_audio_utils.h>
#include <juce_gui_extra/juce_gui_extra.h>

class MannFLProcessor final : public juce::AudioProcessor
{
public:
    MannFLProcessor() : AudioProcessor(BusesProperties()
        .withInput("Input", juce::AudioChannelSet::stereo(), true)
        .withOutput("Output", juce::AudioChannelSet::stereo(), true)) {}
    const juce::String getName() const override { return "MannFL AI"; }
    void prepareToPlay(double, int) override {}
    void releaseResources() override {}
    bool isBusesLayoutSupported(const BusesLayout& l) const override {
        return l.getMainInputChannelSet() == l.getMainOutputChannelSet()
            && (l.getMainOutputChannelSet() == juce::AudioChannelSet::stereo()
                || l.getMainOutputChannelSet() == juce::AudioChannelSet::mono());
    }
    void processBlock(juce::AudioBuffer<float>& buffer, juce::MidiBuffer&) override {
        juce::ScopedNoDenormals guard;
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
};

class MannFLEditor final : public juce::AudioProcessorEditor
{
public:
    explicit MannFLEditor(MannFLProcessor& processor)
        : AudioProcessorEditor(&processor), browser(
            juce::WebBrowserComponent::Options{}
                .withBackend(juce::WebBrowserComponent::Options::Backend::webview2)
                .withWinWebView2Options(juce::WebBrowserComponent::Options::WinWebView2{}
                    .withUserDataFolder(juce::File::getSpecialLocation(juce::File::tempDirectory)
                        .getChildFile("MannFLAI-WebView2")))) {
        addAndMakeVisible(browser);
        addAndMakeVisible(reload);
        reload.setButtonText("Reload dashboard");
        reload.onClick = [this] { browser.goToURL("http://127.0.0.1:8765/"); };
        setResizable(true, true);
        setResizeLimits(360, 480, 1400, 1200);
        setSize(470, 760);
        browser.goToURL("http://127.0.0.1:8765/");
    }
    void resized() override {
        auto area = getLocalBounds();
        reload.setBounds(area.removeFromTop(28).removeFromRight(130));
        browser.setBounds(area);
    }
private:
    juce::WebBrowserComponent browser;
    juce::TextButton reload;
};

juce::AudioProcessorEditor* MannFLProcessor::createEditor() { return new MannFLEditor(*this); }
juce::AudioProcessor* JUCE_CALLTYPE createPluginFilter() { return new MannFLProcessor(); }
