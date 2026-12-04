#!/usr/bin/env python3
"""Opt-in mobile scheduler and render diagnostics on the pinned Darner source."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def replace(rel,old,new):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit(f"Unexpected context {rel}: {old[:100]}")
    p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
p="crates/darner-gpu/src/pipeline/make.rs"
replace(p, "const SCREEN_WORKERS: usize = 2;", """const SCREEN_WORKERS: usize = 2;

// Separate opt-in from the legacy compatibility profile: a bounded wait
// can omit a draw or dispatch, so it must never be advertised as a full fix.
fn alien_recovery() -> bool {
    static ON: OnceLock<bool> = OnceLock::new();
    *ON.get_or_init(|| std::env::var_os("ALIEN_RENDER_RECOVERY").is_some_and(|v| v == "1"))
}

fn alien_worker_layout(general: usize, screen: usize, asked: usize, mobile: bool) -> (usize, usize, usize) {
    if !mobile { return (general, screen, asked); }
    // General workers also take screen and blocked queues. With one worker
    // there must not be two extra compiler threads hidden by the setting.
    (general.clamp(1, 2), 0, 0)
}

#[test]
fn alien_mobile_worker_budget_counts_every_worker() {
    assert_eq!(alien_worker_layout(1, 2, 4, true), (1, 0, 0));
    assert_eq!(alien_worker_layout(8, 2, 4, true), (2, 0, 0));
    assert_eq!(alien_worker_layout(8, 2, 4, false), (8, 2, 4));
}""")
replace(p, """        tracing::info!(workers, "pipeline workers");
        GENERAL_WORKERS.store(workers, Ordering::Relaxed);""","""        let (workers, screens, asked) = alien_worker_layout(
            workers, if screens_first() { SCREEN_WORKERS } else { 0 }, asked_workers(), alien_recovery());
        tracing::info!(workers, screens, asked, total = workers + screens + asked, "pipeline workers");
        GENERAL_WORKERS.store(workers, Ordering::Relaxed);""")
replace(p, """        let screens = if screens_first() { SCREEN_WORKERS } else { 0 };
        for i in 0..workers + screens + asked_workers() {""","""        for i in 0..workers + screens + asked {""")
replace(p, """            } else if p.graphics.is_none() && compute_waits() && compute_room(frame) {""","""            } else if p.graphics.is_none() && compute_waits() && compute_room(frame) && !alien_recovery() {""")
replace(p, """                let frame = crate::frame::current();
                wait(p, frame);
                if p.graphics.is_some() && p.made.get().is_none() {""","""                let frame = crate::frame::current();
                wait(p, frame);
                if alien_recovery() && p.graphics.is_none() && p.made.get().is_none() {
                    static MISSED: AtomicU64 = AtomicU64::new(0);
                    let n = MISSED.fetch_add(1, Ordering::Relaxed) + 1;
                    if n.is_power_of_two() {
                        tracing::warn!(frame, n, shaders = ?p.shaders, "ALIEN compute dispatch not ready; output may be incomplete");
                    }
                }
                if p.graphics.is_some() && p.made.get().is_none() {""")
replace(p, """            let began = Instant::now();
            let made = HostPipeline::build(&self.shaders, self.graphics.as_deref(), Some(driver_oom));
            super::library::note_time(&self.key, began.elapsed().as_millis() as u64);""","""            let began = Instant::now();
            if alien_recovery() {
                tracing::info!(key = %self.key, compute = self.graphics.is_none(), "ALIEN PSO begin");
            }
            let made = HostPipeline::build(&self.shaders, self.graphics.as_deref(), Some(driver_oom));
            if alien_recovery() {
                tracing::info!(key = %self.key, ok = made.is_some(), oom = *driver_oom,
                    elapsed_ms = began.elapsed().as_millis() as u64, "ALIEN PSO end");
            }
            super::library::note_time(&self.key, began.elapsed().as_millis() as u64);""")
# Apply defaults only when not explicitly specified; never modify fence completion.
p="apps/darner/src/play.rs"
replace(p, """    // For the menu: what it shows as the current choices.
    let mut set = |k: &str, v: &str| drop(s.insert(k.to_owned(), v.to_owned()));""","""    if std::env::var_os("ALIEN_RENDER_RECOVERY").is_some_and(|v| v == "1")
        || s.get("ALIEN_RENDER_RECOVERY").is_some_and(|v| v == "1")
    {
        s.insert("ALIEN_RENDER_RECOVERY".into(), "1".into());
        for (key, value) in [
            ("DARNER_PIPELINE_WORKERS", "1"),
            ("DARNER_PRELOAD_JOBS", "1"),
            ("DARNER_SCREEN_WAIT_MS", "2000"),
            ("DARNER_PIPELINE_WAIT_MS", "500"),
            ("DARNER_PIPELINE_WAIT_ONCE_MS", "2000"),
            ("DARNER_SCREEN_WAIT_ONCE", "1"),
            ("DARNER_PIPELINE_WAIT_ALL", "0"),
        ] {
            // Explicit --set values override these defaults, including the
            // legacy launcher-generated ones. This profile is experimental.
            if !more.iter().any(|m| m.split_once('=').is_some_and(|(k, _)| k.trim() == key)) {
                s.insert(key.to_owned(), value.to_owned());
            }
        }
    }
    // For the menu: what it shows as the current choices.
    let mut set = |k: &str, v: &str| drop(s.insert(k.to_owned(), v.to_owned()));""")
print("ALIEN render recovery V2 source patches applied")
