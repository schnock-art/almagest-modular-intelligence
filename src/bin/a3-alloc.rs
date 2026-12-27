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
use ami::transfer::{Bank, Method, Problem, Source};
fn main() {
    let (s, d, p): (Source, Source, Problem) = serde_json::from_reader(std::io::stdin()).unwrap();
    println!("records,live_bank_bytes,method,allocations,requested_bytes");
    for n in [10, 100, 1000, 10000, 100000] {
        let start = LIVE.load(Relaxed);
        let mut bank = Bank::new();
        for i in 0..n {
            let mut r = if i % 1000 == 0 { s.clone() } else { d.clone() };
            if i % 5 == 1 {
                r.example.links = s.example.links.clone();
                r.example.ports = s.example.ports.clone();
                r.example.revision = 0;
            }
            r.id = format!("{i:08}");
            r.example.evidence = format!("group-{}", i / 2);
            if i % 1000 == 0 {
                bank.acquire(&r).unwrap();
            } else {
                bank.reject(&r).unwrap();
            }
        }
        let live = LIVE.load(Relaxed) - start;
        let expected = bank.solve(&p, Method::Compiler).unwrap().answer;
        for (label, method) in [
            ("compiler", Method::Compiler),
            ("hybrid", Method::Hybrid),
            ("scan", Method::Constraint),
        ] {
            COUNT.store(0, Relaxed);
            BYTES.store(0, Relaxed);
            let result = bank.solve(&p, method).unwrap();
            let count = COUNT.load(Relaxed);
            let bytes = BYTES.load(Relaxed);
            assert_eq!(expected, result.answer);
            println!("{n},{live},{label},{count},{bytes}");
        }
    }
}
