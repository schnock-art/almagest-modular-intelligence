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
#[path = "a11-bench/suite.rs"]
mod suite;
fn main() {
    std::hint::black_box(suite::coverage());
    let stdin = std::io::stdin();
    for line in stdin.lines() {
        let (l, w, s): (usize, usize, String) = serde_json::from_str(&line.unwrap()).unwrap();
        let row = suite::workload(
            l,
            w,
            &s,
            100,
            || {
                COUNT.store(0, Relaxed);
                BYTES.store(0, Relaxed);
            },
            || [COUNT.load(Relaxed), BYTES.load(Relaxed)],
        );
        println!("{}", row[3]);
    }
}
