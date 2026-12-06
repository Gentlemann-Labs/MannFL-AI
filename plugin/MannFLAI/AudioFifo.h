#pragma once
#include <array>
#include <atomic>
#include <algorithm>
#include <cstdint>

// One audio-thread producer and one transport-thread consumer. Ownership of
// slots is exchanged only through lock-free acquire/release indices.
class AudioFifo {
public:
    struct Frame { float left, right; };
    static constexpr std::uint32_t capacity = 131072;
    static_assert(std::atomic<std::uint32_t>::is_always_lock_free, "32-bit atomics must be lock free");
    static_assert((capacity & (capacity - 1)) == 0, "Power-of-two capacity required");

    void push(const float* left, const float* right, std::uint32_t count) noexcept {
        auto w = writeIndex.load(std::memory_order_relaxed);
        const auto r = readIndex.load(std::memory_order_acquire);
        const auto n = std::min(count, capacity - (w - r));
        for (std::uint32_t i = 0; i < n; ++i)
            frames[(w + i) & (capacity - 1)] = {left[i], right[i]};
        writeIndex.store(w + n, std::memory_order_release);
        if (n != count) dropped.fetch_add(count - n, std::memory_order_relaxed);
    }

    bool pop(Frame* dest, std::uint32_t count) noexcept {
        const auto r = readIndex.load(std::memory_order_relaxed);
        const auto w = writeIndex.load(std::memory_order_acquire);
        if (w - r < count) return false;
        for (std::uint32_t i = 0; i < count; ++i)
            dest[i] = frames[(r + i) & (capacity - 1)];
        readIndex.store(r + count, std::memory_order_release);
        return true;
    }

    // Only the consumer calls discard.
    void discard() noexcept {
        readIndex.store(writeIndex.load(std::memory_order_acquire), std::memory_order_release);
    }
    std::uint32_t droppedFrames() const noexcept { return dropped.load(std::memory_order_relaxed); }
private:
    std::array<Frame, capacity> frames{};
    alignas(64) std::atomic<std::uint32_t> writeIndex{0};
    alignas(64) std::atomic<std::uint32_t> readIndex{0};
    std::atomic<std::uint32_t> dropped{0};
};
