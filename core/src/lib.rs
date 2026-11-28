//! Chimera Nova's Android-native audio core.
//!
//! The upstream physical voice engine lives under third_party/ and retains its
//! original MIT notice. These C ABI functions are the stable boundary for the
//! JNI adapter that will be added to the Android app.

use chimera_engine::engine::Engine as VocalEngine;
use chimera_engine::voice::human_voice::SourcePatch;
use std::ffi::c_void;
use std::slice;
use std::f32::consts::TAU;

/// Stable native ABI version for compatibility checks.
#[no_mangle]
pub extern "C" fn chimera_engine_version() -> u32 {
    2
}

/// Create a physical-modelled voice engine. Call this away from the real-time
/// audio thread because creating an engine allocates its voice and buffers.
#[no_mangle]
pub extern "C" fn chimera_voice_engine_new(sample_rate_hz: f64) -> *mut c_void {
    if !sample_rate_hz.is_finite() || !(8_000.0..=192_000.0).contains(&sample_rate_hz) {
        return std::ptr::null_mut();
    }
    Box::into_raw(Box::new(VocalEngine::new(sample_rate_hz))).cast()
}

/// Destroy an engine handle returned by chimera_voice_engine_new.
///
/// # Safety
/// The handle must be null or a live handle returned by this library, and must
/// not be used again after this call.
#[no_mangle]
pub unsafe extern "C" fn chimera_voice_engine_destroy(handle: *mut c_void) {
    if !handle.is_null() {
        // SAFETY: guaranteed by this function's caller contract.
        drop(unsafe { Box::from_raw(handle.cast::<VocalEngine>()) });
    }
}

/// Render audio into a caller-owned mono f32 buffer.
///
/// # Safety
/// The handle must be a live engine handle created by this library. If output
/// is non-null, it must point to at least frames writable f32 samples. The same
/// handle must not be rendered or changed concurrently from multiple threads.
#[no_mangle]
pub unsafe extern "C" fn chimera_voice_engine_render(
    handle: *mut c_void,
    output: *mut f32,
    frames: usize,
) -> u8 {
    if handle.is_null() || output.is_null() || frames == 0 || frames > 1_048_576 {
        return 0;
    }
    // SAFETY: both pointers and buffer length are required by the caller contract.
    let engine = unsafe { &mut *handle.cast::<VocalEngine>() };
    // SAFETY: output must address frames writable samples per the caller contract.
    let samples = unsafe { slice::from_raw_parts_mut(output, frames) };
    engine.render(samples);
    1
}

/// Set the human voice fundamental frequency in Hz.
///
/// # Safety
/// handle must be a live engine handle and must not be used concurrently.
#[no_mangle]
pub unsafe extern "C" fn chimera_voice_engine_set_pitch(
    handle: *mut c_void,
    frequency_hz: f64,
) -> u8 {
    if handle.is_null() || !frequency_hz.is_finite() {
        return 0;
    }
    // SAFETY: handle validity is part of the caller contract.
    let engine = unsafe { &mut *handle.cast::<VocalEngine>() };
    let patch = SourcePatch::f0(frequency_hz.clamp(40.0, 1_000.0));
    engine.set_source(&patch);
    1
}

/// Set vocal fold gate/breath level (0.0 to 1.5).
///
/// # Safety
/// handle must be a live engine handle and must not be used concurrently.
#[no_mangle]
pub unsafe extern "C" fn chimera_voice_engine_set_gate(
    handle: *mut c_void,
    level: f64,
) -> u8 {
    if handle.is_null() || !level.is_finite() {
        return 0;
    }
    // SAFETY: handle validity is part of the caller contract.
    let engine = unsafe { &mut *handle.cast::<VocalEngine>() };
    engine.set_gate(level.clamp(0.0, 1.5));
    1
}

/// Render a small additive test tone into a caller-owned output buffer.
pub fn render_harmonic_tone(
    output: &mut [f32],
    frequency_hz: f32,
    sample_rate_hz: f32,
    amplitude: f32,
) {
    if !sample_rate_hz.is_finite() || sample_rate_hz <= 0.0 {
        output.fill(0.0);
        return;
    }

    let nyquist = sample_rate_hz * 0.5;
    let frequency = if frequency_hz.is_finite() {
        frequency_hz.clamp(20.0, (nyquist - 1.0).max(20.0))
    } else {
        220.0
    };
    let level = if amplitude.is_finite() {
        amplitude.clamp(0.0, 1.0)
    } else {
        0.0
    };

    for (index, sample) in output.iter_mut().enumerate() {
        let time = index as f32 / sample_rate_hz;
        let phase = TAU * frequency * time;
        let fundamental = phase.sin();
        let second = 0.28 * (phase * 2.0).sin();
        let third = 0.10 * (phase * 3.0).sin();
        *sample = (fundamental + second + third) * (level * 0.70);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn renders_finite_test_tone_samples() {
        let mut output = [0.0_f32; 256];
        render_harmonic_tone(&mut output, 220.0, 44_100.0, 0.5);
        assert!(output.iter().all(|sample| sample.is_finite()));
        assert!(output.iter().any(|sample| sample.abs() > 0.01));
    }

    #[test]
    fn invalid_sample_rate_silences_test_tone() {
        let mut output = [1.0_f32; 8];
        render_harmonic_tone(&mut output, 220.0, 0.0, 1.0);
        assert!(output.iter().all(|sample| *sample == 0.0));
    }

    #[test]
    fn upstream_voice_engine_initializes_and_renders() {
        let mut engine = VocalEngine::new(44_100.0);
        engine.set_gate(0.9);
        let mut output = [0.0_f32; 512];
        engine.render(&mut output);
        assert!(output.iter().all(|sample| sample.is_finite()));
    }
}
