use core::hint::black_box;
use criterion::{Criterion, criterion_group, criterion_main};

/// Benchmarks the default greeting returned by `noiselab::message`.
fn bench_method(criterion: &mut Criterion) {
    criterion.bench_function("message", |bencher| {
        bencher.iter(|| black_box(noiselab::message()));
    });
}

criterion_group!(benches, bench_method);
criterion_main!(benches);
