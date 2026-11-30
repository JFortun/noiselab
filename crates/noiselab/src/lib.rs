/// Returns the default greeting for the `noiselab` binary.
///
/// # Examples
///
/// ```
/// assert_eq!(noiselab::message(), "Hello, world!");
/// ```
#[must_use]
pub const fn message() -> &'static str {
    "Hello, world!"
}

#[cfg(test)]
mod tests;
