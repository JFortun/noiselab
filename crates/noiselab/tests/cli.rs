use core::time::Duration;
use std::process::Command;
use std::thread;
use std::time::Instant;

/// Spawns the binary and asserts it is still running after a grace period
/// (the window loop never exits on its own, so an early exit means a crash).
#[cfg(test)]
mod tests {
    use super::*;

    const STARTUP_GRACE: Duration = Duration::from_secs(5);

    /// # Panics
    ///
    /// Panics if the binary cannot be spawned, exited during startup, or could
    /// not be terminated afterwards.
    #[test]
    fn noiselab_starts_window_loop() {
        let mut child = Command::new(env!("CARGO_BIN_EXE_noiselab"))
            .spawn()
            .unwrap_or_else(|error| panic!("failed to spawn noiselab binary: {error}"));

        let deadline = Instant::now() + STARTUP_GRACE;
        loop {
            match child.try_wait() {
                Ok(Some(status)) => panic!(
                    "noiselab exited during startup with status {status} (expected to keep running)"
                ),
                Ok(None) => {
                    if Instant::now() >= deadline {
                        break;
                    }
                    thread::sleep(Duration::from_millis(100));
                }
                Err(error) => panic!("failed to query noiselab status: {error}"),
            }
        }

        child
            .kill()
            .unwrap_or_else(|error| panic!("failed to terminate noiselab binary: {error}"));
        child
            .wait()
            .unwrap_or_else(|error| panic!("failed to reap noiselab binary: {error}"));
    }
}
