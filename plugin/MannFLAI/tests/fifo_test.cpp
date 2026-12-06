#include "../AudioFifo.h"
#include <cassert>
#include <iostream>
#include <thread>
#include <vector>

int main() {
    AudioFifo fifo;
    std::vector<float> left(AudioFifo::capacity + 17, 0.25f), right(left.size(), -0.5f);
    fifo.push(left.data(), right.data(), static_cast<unsigned>(left.size()));
    assert(fifo.droppedFrames() == 17);
    AudioFifo::Frame out[256];
    for (unsigned n=0; n < AudioFifo::capacity/256; ++n) {
        assert(fifo.pop(out, 256));
        for (auto frame: out) { assert(frame.left == 0.25f); assert(frame.right == -0.5f); }
    }
    assert(!fifo.pop(out, 256));
    fifo.push(left.data(), right.data(), 100);
    fifo.discard();
    assert(!fifo.pop(out, 1));
    // Exercise several ring wraps with one producer and one consumer.
    AudioFifo queue;
    constexpr unsigned blocks=10000, size=64;
    std::atomic<unsigned> ready{0};
    std::thread producer([&] {
        float l[size], r[size];
        for(unsigned i=0; i<blocks; ++i) {
            while (ready.load(std::memory_order_acquire) != i) std::this_thread::yield();
            for(unsigned j=0;j<size;++j) { l[j]=float(i); r[j]=-float(i); }
            queue.push(l,r,size);
        }
    });
    for(unsigned i=0;i<blocks;++i) {
        AudioFifo::Frame batch[size];
        while(!queue.pop(batch,size)) std::this_thread::yield();
        for (auto frame:batch) { assert(frame.left==float(i)); assert(frame.right==-float(i)); }
        ready.store(i+1,std::memory_order_release);
    }
    producer.join();
    assert(queue.droppedFrames()==0);
    std::cout << "AudioFifo tests passed\n";
}
