#ifndef CHIMERA_NOVA_CORE_H
#define CHIMERA_NOVA_CORE_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

uint32_t chimera_engine_version(void);
void *chimera_voice_engine_new(double sample_rate_hz);
void chimera_voice_engine_destroy(void *handle);
uint8_t chimera_voice_engine_render(void *handle, float *output, size_t frames);
uint8_t chimera_voice_engine_set_pitch(void *handle, double frequency_hz);
uint8_t chimera_voice_engine_set_gate(void *handle, double level);

#ifdef __cplusplus
}
#endif

#endif /* CHIMERA_NOVA_CORE_H */
