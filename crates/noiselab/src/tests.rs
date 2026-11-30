use super::message;

/// Tests the default greeting returned by [`message`](crate::message).
///
/// # Panics
///
/// Panics if the greeting does not match `"Hello, world!"`.
#[test]
fn message_returns_hello_world() {
    assert_eq!(message(), "Hello, world!");
}
