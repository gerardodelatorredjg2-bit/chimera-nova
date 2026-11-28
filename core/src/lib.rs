//! Initial DSP primitives for Chimera Nova.
//!
//! The first implementation renders a simple harmonic reference tone. It is
//! not yet a complete vocal tract, phoneme, speech, or singing synthesizer.

use std::f32::consts::TAU;

/// Render a short harmonic test tone into a caller-owned output buffer.
///
/// This function does not allocate and can be called from a real-time audio
/// callback when the caller provides a valid buffer.
///
/// # Arguments
/// * `output` - destination samples, normalized approximately to [-1.0, 1.0]
/// * `frequency_hz` - fundamental frequency
/// * `sample_rate_hz` - audio sample rate
/// * `amplitude` - output level in the range 0.0..=1.0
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

/// Stable ABI marker for native-library packaging checks.
#[no_mangle]
pub extern "C" fn chimera_engine_version() -> u32 {
    1
}

/// Render a harmonic tone into memory supplied by the caller.
///
/// Returns 1 on success and 0 when arguments are invalid.
///
/// # Safety
/// When `output` is non-null, it must point to a writable buffer containing
/// at least `frames` contiguous `f32` values.
#[no_mangle]
pub unsafe extern "C" fn chimera_render_harmonic_tone(
    output: *mut f32,
    frames: usize,
    frequency_hz: f32,
    sample_rate_hz: f32,
    amplitude: f32,
) -> u8 {
    if output.is_null() || frames == 0 {
        return 0;
    }

    // SAFETY: the caller contract requires a valid, writable buffer of frames f32s.
    let samples = unsafe { std::slice::from_raw_parts_mut(output, frames) };
    render_harmonic_tone(samples, frequency_hz, sample_rate_hz, amplitude);
    1
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn renders_finite_samples() {
        let mut output = [0.0_f32; 256];
        render_harmonic_tone(&mut output, 220.0, 44_100.0, 0.5);
        assert!(output.iter().all(|sample| sample.is_finite()));
        assert!(output.iter().any(|sample| sample.abs() > 0.01));
    }

    #[test]
    fn invalid_sample_rate_silences_output() {
        let mut output = [1.0_f32; 8];
        render_harmonic_tone(&mut output, 220.0, 0.0, 1.0);
        assert!(output.iter().all(|sample| *sample == 0.0));
    }

    #[test]
    fn amplitude_is_clamped() {
        let mut low = [0.0_f32; 64];
        let mut high = [0.0_f32; 64];
        render_harmonic_tone(&mut low, 220.0, 44_100.0, -2.0);
        render_harmonic_tone(&mut high, 220.0, 44_100.0, 4.0);
        assert!(low.iter().all(|sample| *sample == 0.0));
        assert!(high.iter().all(|sample| sample.abs() <= 1.0));
    }
}
