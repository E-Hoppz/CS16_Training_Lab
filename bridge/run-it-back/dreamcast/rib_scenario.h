/* CSTL Run It Back, Dreamcast / ClockSrc in-engine module.
   Baked into the ClockSrc CDI, NOT a separate monitor process.
   Fixed-size, no heap, no JSON on device: PC side converts scenario JSON
   to this binary struct, baked into CDI as /cstl/scenarios.bin or loaded
   from VMU. SH-4 friendly, AICA untouched (audio clock stays ClockSrc). */
#ifndef RIB_SCENARIO_H
#define RIB_SCENARIO_H
#include <stdint.h>
#define RIB_MAGIC 0x52494231u /* "RIB1" */
#define RIB_MAX_SCENARIOS 64
typedef struct {
  uint32_t magic; uint32_t id_lo; uint16_t round_no; uint8_t headshot;
  uint8_t win_target; uint8_t wins; uint8_t losses; uint8_t victim_hp;
  uint8_t killer_hp; char map[16]; char weapon[12];
  float victim_pos[3]; float victim_ang[3];
  float killer_pos[3]; float killer_ang[3];
} rib_scenario_t; /* 96 bytes, static array = 6KB for 64 scenarios */
typedef struct {
  uint32_t magic; uint16_t count; uint16_t reserved;
  rib_scenario_t scenarios[RIB_MAX_SCENARIOS];
} rib_pack_t;
/* Hooks inside ClockSrc engine loop, same names as PC hook bus:
   rib_on_scenario_created, rib_on_drill_generated, rib_on_drill_result.
   Drill result writes back to VMU save, PC syncs VMU -> CSDOGTAG later. */
#endif
