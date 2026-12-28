mod work;
fn main() {
    work::worker(|| {}, || [0; 2]);
}
