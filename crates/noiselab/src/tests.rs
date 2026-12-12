use super::run;
use core::hint::black_box;

/// The real behavior check is `tests/cli.rs` (spawns the binary, asserts the
/// window loop stays alive). This only keeps `run` referenced; it is never
/// called here because it blocks forever.
#[test]
fn app_entry_point_is_referenceable() {
    let run_ptr: fn() = run;
    black_box(run_ptr);
}
