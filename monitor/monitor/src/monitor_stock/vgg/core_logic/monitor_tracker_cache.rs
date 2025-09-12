use std::sync::{OnceLock};
use std::sync::atomic::{AtomicU32, Ordering};


/// This is a thread safe cache of how many proxies have been used.
/// This is used to help our monitor tasks switch proxies when one burns out.
#[derive(Debug)]
struct MonitorProxyTracker { 
    pub num_proxies_used: AtomicU32,
}

impl MonitorProxyTracker {
    /// Creates a new struct.
    pub fn new() -> Self {
        Self { num_proxies_used: AtomicU32::new(0) }
    }
}

/// Our proxy tracker cache
static MONITOR_PROXY_TRACKER: OnceLock<MonitorProxyTracker> = OnceLock::new();

/// Get the tracker.
pub fn get_monitor_proxy_tracker() -> &'static MonitorProxyTracker {
    MONITOR_PROXY_TRACKER.get_or_init(MonitorProxyTracker::new)
}

/// Bump tracker.
pub fn bump_proxy_tracker() -> u32 {
    get_monitor_proxy_tracker().num_proxies_used.fetch_add(1, Ordering::Relaxed) + 1
}

/// Get current usage.
pub fn get_current_proxy_number() -> u32 {
    get_monitor_proxy_tracker().num_proxies_used.load(Ordering::Relaxed)
}


#[cfg(all(test, not(any(feature = "integration-test", feature = "integration-test-long-running"))))]
mod tests {
    use super::*;
    use std::sync::{Mutex, OnceLock};
    use std::sync::atomic::Ordering;
    use std::thread;

    // Serialize tests since they share a global counter.
    static TEST_GUARD: OnceLock<Mutex<()>> = OnceLock::new();
    fn guard() -> std::sync::MutexGuard<'static, ()> {
        TEST_GUARD.get_or_init(|| Mutex::new(())).lock().unwrap()
    }

    fn reset_counter() {
        // Ensure the OnceLock is initialized, then reset the atomic.
        get_monitor_proxy_tracker()
            .num_proxies_used
            .store(0, Ordering::Relaxed);
    }

    #[test]
    fn initial_is_zero() {
        let _g = guard();
        reset_counter();
        assert_eq!(get_current_proxy_number(), 0);
    }

    #[test]
    fn bump_increments_and_returns_new_value() {
        let _g = guard();
        reset_counter();

        let v1 = bump_proxy_tracker();
        assert_eq!(v1, 1);
        assert_eq!(get_current_proxy_number(), 1);

        let v2 = bump_proxy_tracker();
        assert_eq!(v2, 2);
        assert_eq!(get_current_proxy_number(), 2);
    }

    #[test]
    fn singleton_tracker_instance() {
        let _g = guard();
        // The OnceLock should always return the same instance.
        let p1 = get_monitor_proxy_tracker() as *const _;
        let p2 = get_monitor_proxy_tracker() as *const _;
        assert_eq!(p1, p2, "tracker instance is not a singleton");
    }

    #[test]
    fn concurrent_bumps_are_counted() {
        let _g = guard();
        reset_counter();

        let threads = 4;
        let per_thread = 1_000;
        let mut handles = Vec::new();

        for _ in 0..threads {
            handles.push(thread::spawn(move || {
                for _ in 0..per_thread {
                    bump_proxy_tracker();
                }
            }));
        }

        for h in handles {
            h.join().expect("thread join failed");
        }

        assert_eq!(
            get_current_proxy_number(),
            threads * per_thread,
            "final count mismatch after concurrent bumps"
        );
    }
}
