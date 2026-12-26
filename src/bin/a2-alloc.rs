//! Isolated allocation diagnostics. Never linked into timed workers.
use ami::a2::{self, Input, Route, Template};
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
fn main() {
    let xs: Vec<Input> =
        serde_json::from_slice(&std::fs::read(std::env::args().nth(1).unwrap()).unwrap()).unwrap();
    for q in a2::TASKS {
        let before = LIVE.load(Relaxed);
        let t = Template::new(&xs[0], q).unwrap();
        let retained = LIVE.load(Relaxed) - before;
        for route in [Route::Fixed, Route::Fresh, Route::Reuse, Route::Text] {
            COUNT.store(0, Relaxed);
            BYTES.store(0, Relaxed);
            for r in &xs {
                std::hint::black_box(a2::run(r, q, route, Some(&t)).unwrap());
            }
            let count = COUNT.load(Relaxed);
            let bytes = BYTES.load(Relaxed);
            println!("{q:?} {route:?} {count} {bytes} {retained} {}", xs.len());
        }
    }
}
