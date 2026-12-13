use criterion::{Criterion, criterion_group, criterion_main};

/// Placeholder benchmark.
fn bench_placeholder(criterion: &mut Criterion) {
    criterion.bench_function("placeholder", |bencher| {
        bencher.iter(u64::default);
    });
}

criterion_group!(benches, bench_placeholder);
criterion_main!(benches);
