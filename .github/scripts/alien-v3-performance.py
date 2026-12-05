#!/usr/bin/env python3
"""Preserve shader cache identity and coalesce duplicate cold translations."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def change(rel,old,new):
    p=root/rel
    s=p.read_text(encoding="utf-8")
    if s.count(old)!=1: raise SystemExit(f"Unexpected source context: {rel}: {old[:100]}")
    p.write_text(s.replace(old,new,1),encoding="utf-8",newline="\n")
p="crates/darner-pipeline/src/cache.rs"
change(p,'''    pub fn new(converter: &dyn Converter, input: &[u8]) -> Self {
        let mut h = blake3::Hasher::new();''','''    pub fn new(converter: &dyn Converter, input: &[u8]) -> Self {
        Self::new_parts(converter, &[input])
    }

    /// Hash the same byte stream without allocating a concatenated buffer.
    pub fn new_parts(converter: &dyn Converter, parts: &[&[u8]]) -> Self {
        let mut h = blake3::Hasher::new();''')
change(p,'''        h.update(input);
        CacheKey(h.finalize())''','''        for part in parts { h.update(part); }
        CacheKey(h.finalize())''')
change(p,'''    /// Convert and atomically publish without looking for an existing entry.''','''    /// Serialize a caller's validated miss and conversion for this exact key.
    /// Callers must recheck after entering and must not recursively acquire it.
    /// No registry lock is held while running the closure.
    pub fn with_key_flight<T>(&self, key: &CacheKey, work: impl FnOnce() -> T) -> T {
        let path = self.path_for(key);
        let root = std::fs::canonicalize(&self.root).unwrap_or_else(|_| self.root.clone());
        let gate_path = root.join(path.strip_prefix(&self.root).expect("cache key is under root"));
        let flight = Flight::acquire(&gate_path);
        let _guard = flight.lock();
        work()
    }

    /// Convert and atomically publish without looking for an existing entry.''')
change(p,'''    #[test]
    fn converts_once_then_hits()''','''    #[test]
    fn alien_v3_segmented_key_is_byte_identical() {
        let converter = Upper { version: 7, runs: AtomicUsize::new(0) };
        let input = vec![42u8; 8193];
        // Include splits across the BLAKE3 chunk boundary and empty parts.
        for split in [0, 1, 31, 32, 1023, 1024, 1025, input.len()] {
            assert_eq!(CacheKey::new(&converter, &input),
                CacheKey::new_parts(&converter, &[&input[..split], b"", &input[split..]]));
        }
    }

    #[test]
    fn converts_once_then_hits()''')
p="crates/darner-gpu/src/shader_cache.rs"
change(p,'''    let input = [&build[..], container].concat();
    let mut converter = Translate {''','''    let mut converter = Translate {''')
change(p,'''    let key = CacheKey::new(&converter, &input);
    let path = cache.path_for(&key);
    if let Some(shader) = std::fs::read(&path).ok().and_then(|bytes| decode(&bytes)) {''','''    let key = CacheKey::new_parts(&converter, &[&build[..], container]);
    let path = cache.path_for(&key);
    let read_valid = || {
        let shader = std::fs::read(&path).ok().and_then(|bytes| decode(&bytes))?;
        if !darner_shader::emit::sampled_marks_on() && shader.root_uavs.contains(&darner_shader::emit::SLOT_SAMPLED) {
            return None;
        }
        HITS.fetch_add(1, Ordering::Relaxed);
        Cache::mark_used(&path);
        tracing::debug!(entry = %entry_name(&path), "shader from the cache");
        Some(shader)
    };
    if let Some(shader) = read_valid() { return Ok(shader); }
    // Only cold or damaged entries take a gate. Another worker may have
    // finished the same translation while we waited. Distinct keys stay parallel.
    cache.with_key_flight(&key, || {
    if let Some(shader) = read_valid() { return Ok(shader); }
    if let Some(shader) = std::fs::read(&path).ok().and_then(|bytes| decode(&bytes)) {''')
change(p,'''    let published = cache.convert_and_store(&key, &converter, &input);''','''    // The full input allocation is needed only for actual conversions.
    let input = [&build[..], container].concat();
    let published = cache.convert_and_store(&key, &converter, &input);''')
change(p,'''    Err(format!("{:#}", published.expect_err("successful conversion retains its shader")))
}''','''    Err(format!("{:#}", published.expect_err("successful conversion retains its shader")))
    })
}''')
change(p,'''    /// No more than the limit translate at once, and every one gets a turn.''','''    #[test]
    fn alien_v3_concurrent_shader_misses_translate_once() {
        let dir = tempfile::tempdir().unwrap();
        let cache = Cache::open(dir.path()).unwrap();
        let runs = AtomicU64::new(0);
        let start = std::sync::Barrier::new(8);
        std::thread::scope(|scope| {
            for _ in 0..8 {
                let (cache, runs, start) = (&cache, &runs, &start);
                scope.spawn(move || {
                    start.wait();
                    let result = cached(cache, &[19; 32], b"same shader", |_| {
                        runs.fetch_add(1, Ordering::Relaxed);
                        std::thread::sleep(std::time::Duration::from_millis(30));
                        Ok(shader())
                    });
                    assert_eq!(result, Ok(shader()));
                });
            }
        });
        assert_eq!(runs.load(Ordering::Relaxed), 1);
    }

    /// No more than the limit translate at once, and every one gets a turn.''')
print("ALIEN V3 cache identity-preserving optimizations applied")
