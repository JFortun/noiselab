// A hello-world entry point is expected to write to stdout; this is the one
// deliberate exception to the workspace-wide `print_stdout` restriction.
#[allow(
    clippy::print_stdout,
    reason = "a hello-world entry point is expected to write to stdout"
)]
fn main() {
    println!("{}", noiselab::message());
}
