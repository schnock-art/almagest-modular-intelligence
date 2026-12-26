//! Isolated allocation diagnostics. Never linked into timed workers.

use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
struct Meter;
static COUNT: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);
static LIVE: AtomicUsize = AtomicUsize::new(0);
// SAFETY: forward layouts and pointers unchanged to System. Counters never allocate.
unsafe impl GlobalAlloc for Meter {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        let p = unsafe { System.alloc(l) };
        if !p.is_null() {
            COUNT.fetch_add(1, Relaxed);
            BYTES.fetch_add(l.size(), Relaxed);
            LIVE.fetch_add(l.size(), Relaxed);
        }
        p
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        LIVE.fetch_sub(l.size(), Relaxed);
        unsafe { System.dealloc(p, l) }
    }
}
#[global_allocator]
static ALLOC: Meter = Meter;
#[path = "r1_support/synthetic.rs"]
mod synthetic;
use ami::memory::*;
fn main() {
    for n in [10, 100, 1000, 10000, 100000] {
        let mut s = Store::new(Space::Development, n, 100000000);
        let before = LIVE.load(Relaxed);
        COUNT.store(0, Relaxed);
        BYTES.store(0, Relaxed);
        for i in 0..n {
            s.put(Space::Development, synthetic::synthetic(i), None)
                .unwrap();
        }
        let live = LIVE.load(Relaxed) - before;
        let allocations = COUNT.load(Relaxed);
        let bytes = BYTES.load(Relaxed);
        let q = synthetic::synthetic(n / 2);
        COUNT.store(0, Relaxed);
        for _ in 0..1000 {
            std::hint::black_box(s.retrieve(Space::Development, &q.id, &q.scope, 1).unwrap());
        }
        let reads = COUNT.load(Relaxed);
        println!("{n},{live},{allocations},{bytes},{reads}");
    }
}
