use std::process::Command;

/// Runs the `noiselab` binary and checks that it prints the default greeting.
#[cfg(test)]
mod tests {
    use super::*;

    /// Runs the binary and asserts on its output.
    ///
    /// # Panics
    ///
    /// Panics if the binary cannot be spawned, if it exits unsuccessfully, if stdout is not exactly `"Hello, world!\n"`, or if stderr is not empty.
    #[test]
    fn noiselab_prints_hello_world() {
        let output = Command::new(env!("CARGO_BIN_EXE_noiselab"))
            .output()
            .unwrap_or_else(|error| panic!("failed to run noiselab binary: {error}"));

        assert!(output.status.success());
        assert_eq!(output.stdout, b"Hello, world!\n");
        assert_eq!(output.stderr, b"");
    }
}
