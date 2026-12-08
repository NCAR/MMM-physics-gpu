# GPU status of the MMM-physics schemes in MPAS-A

Which MMM-physics schemes run on the GPU (OpenACC, CUDA managed memory) when MPAS-A uses them,
by MPAS-A physics suite, and how far each is validated. Schemes in MPAS-A itself (RRTMG,
cld_fraction, Noah, Thompson, Grell-Freitas) are tracked in NCAR/MPAS-Model-CI.

- 🧪 a CPU unit test exists (pFUnit, NCAR/MPAS-Model-CI `tests/unit`)
- ✅ ported and validated on the GPU: an MPAS-A GPU ensemble consistency test (ECT) passed
  with these exact files
- 🔶 ported (OpenACC directives present), not validated with the current files
- ❌ not ported: runs on the CPU
- 😀 optimized on the CPU and the GPU
- ² validated in another suite only (shared scheme)
- blank: not in that suite

Generated 2026-12-08 by `tools/gpu_scheme_status.py` for `gpu-openacc` (`540322c`).
GPU ECT passes read: 31, of which 22 cover the current files of at least one
scheme (listed at the end). The table shows the newest one per scheme.
Unit tests read from: MPAS-Model-CI `origin/unit-test-wsm6` (1bb50d938).
ECT checks statistical consistency with a CPU ensemble; it is not a bit-for-bit test.

| Scheme | Slot | mesoscale_reference | convection_permitting | `!$acc` lines | Last GPU validation |
|---|---|:-:|:-:|--:|---|
| **✅ / schemes in suite** | | **5/5** | **1/3** | | |
| `mp_wsm6` | microphysics | 🧪 ✅ |  | 154 | GPU ECT gpu_main2 (job 8391150), commit `540322c`, mesoscale_reference |
| `cu_ntiedtke` | convection | ✅ |  | 398 | GPU ECT gpu_main2 (job 8391150), commit `540322c`, mesoscale_reference |
| `bl_ysu` | pbl | ✅ |  | 269 | GPU ECT gpu_main2 (job 8391150), commit `540322c`, mesoscale_reference |
| `bl_ysu_gwdo` | gwdo | ✅ | ✅² | 102 | GPU ECT gpu_main2 (job 8391150), commit `540322c`, mesoscale_reference |
| `sf_monin_obukhov_rev` | surface layer | ✅ |  | 67 | GPU ECT gpu_main2 (job 8391150), commit `540322c`, mesoscale_reference |
| `bl_mynn` | pbl |  | ❌ | 0 |  |
| `sf_mynn` | surface layer |  | ❌ | 0 |  |

## Details by scheme

Per file: every subroutine and function and its `!$acc` line count. One-time setup routines
(names with init, final or table) are listed but not counted. A routine with 0 lines may still
run on the GPU when it is inlined or called from a ported loop; check `-Minfo=accel`.

### `mp_wsm6`

Reflectivity (refl10cm_wsm6, mp_radar) stays on the host. nislfv sedimentation uses per-thread arrays: set NV_ACC_CUDA_HEAPSIZE (2 GB worked for one rank on 41k columns).

<details><summary><code>mp_wsm6.F90</code>: 116 <code>!$acc</code> lines; 7/10 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `mp_wsm6_init` (one-time) | subroutine | 5 |  |
| `mp_wsm6_finalize` (one-time) | subroutine | 0 |  |
| `mp_wsm6_run` | subroutine | 86 |  |
| `rgmma` | function | 0 |  |
| `fpvs` | function | 0 |  |
| `slope_wsm6` | subroutine | 3 |  |
| `slope_rain` | subroutine | 1 | yes |
| `slope_snow` | subroutine | 1 | yes |
| `slope_graup` | subroutine | 1 | yes |
| `nislfv_rain_plm` | subroutine | 5 |  |
| `nislfv_rain_plm6` | subroutine | 5 |  |
| `refl10cm_wsm6` | subroutine | 0 |  |

</details>

<details><summary><code>mp_wsm6_effectRad.F90</code>: 18 <code>!$acc</code> lines; 1/1 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `mp_wsm6_effectRad_init` (one-time) | subroutine | 0 |  |
| `mp_wsm6_effectRad_finalize` (one-time) | subroutine | 0 |  |
| `mp_wsm6_effectRad_run` | subroutine | 18 |  |

</details>

<details><summary><code>mp_radar.F90</code>: 20 <code>!$acc</code> lines; 0/8 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `radar_init` (one-time) | subroutine | 6 |  |
| `rayleigh_soak_wetgraupel` | subroutine | 0 |  |
| `wgamma` | function | 0 |  |
| `gammln` | function | 0 |  |
| `get_m_mix_nested` | function | 0 |  |
| `get_m_mix` | function | 0 |  |
| `m_complex_maxwellgarnett` | function | 0 |  |
| `m_complex_water_ray` | function | 0 |  |
| `m_complex_ice_maetzler` | function | 0 |  |

</details>

### `cu_ntiedtke`

cuadjtqn needs !pgi$r opt=1 (nvfortran miscompiles it at -O2). Slowest scheme on the GPU; faster cuascn on local branch opt-cuascn, not pushed.

<details><summary><code>cu_ntiedtke.F90</code>: 398 <code>!$acc</code> lines; 18/18 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `cu_ntiedtke_init` (one-time) | subroutine | 1 |  |
| `cu_ntiedtke_finalize` (one-time) | subroutine | 0 |  |
| `cu_ntiedtke_run` | subroutine | 25 |  |
| `cumastrn` | subroutine | 125 |  |
| `cuinin` | subroutine | 21 |  |
| `cutypen` | subroutine | 62 |  |
| `cuascn` | subroutine | 43 |  |
| `cudlfsn` | subroutine | 13 |  |
| `cuddrafn` | subroutine | 25 |  |
| `cuflxn` | subroutine | 25 |  |
| `cudtdqn` | subroutine | 13 |  |
| `cududvn` | subroutine | 21 |  |
| `cuadjtqn` | subroutine | 9 |  |
| `cubasmcn` | subroutine | 3 |  |
| `cuentrn` | subroutine | 6 |  |
| `foealfa` | function | 1 | yes |
| `foelhm` | function | 1 | yes |
| `foeewm` | function | 1 | yes |
| `foedem` | function | 1 | yes |
| `foeldcpm` | function | 1 | yes |

</details>

### `bl_ysu`

<details><summary><code>bl_ysu.F90</code>: 269 <code>!$acc</code> lines; 4/4 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `bl_ysu_init` (one-time) | subroutine | 0 |  |
| `bl_ysu_finalize` (one-time) | subroutine | 0 |  |
| `bl_ysu_run` | subroutine | 215 |  |
| `tridi2n` | subroutine | 32 |  |
| `tridin_ysu` | subroutine | 21 |  |
| `get_pblh` | subroutine | 1 | yes |

</details>

### `bl_ysu_gwdo`

<details><summary><code>bl_gwdo.F90</code>: 102 <code>!$acc</code> lines; 1/1 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `bl_gwdo_init` (one-time) | subroutine | 0 |  |
| `bl_gwdo_finalize` (one-time) | subroutine | 0 |  |
| `bl_gwdo_run` | subroutine | 102 |  |

</details>

### `sf_monin_obukhov_rev`

<details><summary><code>sf_sfclayrev.F90</code>: 67 <code>!$acc</code> lines; 4/4 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `sf_sfclayrev_init` (one-time) | subroutine | 1 |  |
| `sf_sfclayrev_finalize` (one-time) | subroutine | 0 |  |
| `sf_sfclayrev_run` | subroutine | 54 |  |
| `zolri` | function | 1 | yes |
| `zolri2` | function | 1 | yes |
| `psim_stable_full` (one-time) | function | 1 | yes |
| `psih_stable_full` (one-time) | function | 1 | yes |
| `psim_unstable_full` (one-time) | function | 1 | yes |
| `psih_unstable_full` (one-time) | function | 1 | yes |
| `psim_stable` (one-time) | function | 1 | yes |
| `psih_stable` (one-time) | function | 1 | yes |
| `psim_unstable` (one-time) | function | 1 | yes |
| `psih_unstable` (one-time) | function | 1 | yes |
| `depth_dependent_z0` | function | 1 | yes |

</details>

### `bl_mynn`

MPAS-Dev/MPAS-Model PR #1455 (MYNN-EDMF, open) changes this code.

<details><summary><code>bl_mynn.F90</code>: 0 <code>!$acc</code> lines; 0/1 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `bl_mynn_init` (one-time) | subroutine | 0 |  |
| `bl_mynn_finalize` (one-time) | subroutine | 0 |  |
| `bl_mynn_run` | subroutine | 0 |  |

</details>

<details><summary><code>bl_mynn_subroutines.F90</code>: 0 <code>!$acc</code> lines; 0/23 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `mym_initialize` (one-time) | subroutine | 0 |  |
| `mym_level2` | subroutine | 0 |  |
| `mym_length` | subroutine | 0 |  |
| `boulac_length0` | subroutine | 0 |  |
| `boulac_length` | subroutine | 0 |  |
| `mym_turbulence` | subroutine | 0 |  |
| `mym_predict` | subroutine | 0 |  |
| `mym_condensation` | subroutine | 0 |  |
| `mynn_tendencies` | subroutine | 0 |  |
| `moisture_check` | subroutine | 0 |  |
| `mynn_mix_chem` | subroutine | 0 |  |
| `retrieve_exchange_coeffs` | subroutine | 0 |  |
| `tridiag` | subroutine | 0 |  |
| `tridiag2` | subroutine | 0 |  |
| `tridiag3` | subroutine | 0 |  |
| `GET_PBLH` | subroutine | 0 |  |
| `DMP_mf` | subroutine | 0 |  |
| `condensation_edmf` | subroutine | 0 |  |
| `condensation_edmf_r` | subroutine | 0 |  |
| `DDMF_JPL` | subroutine | 0 |  |
| `SCALE_AWARE` | subroutine | 0 |  |
| `phim` | function | 0 |  |
| `phih` | function | 0 |  |
| `topdown_cloudrad` | subroutine | 0 |  |

</details>

<details><summary><code>mynn_shared.F90</code>: 0 <code>!$acc</code> lines; 0/3 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `esat_blend` | function | 0 |  |
| `qsat_blend` | function | 0 |  |
| `xl_blend` | function | 0 |  |

</details>

### `sf_mynn`

<details><summary><code>sf_mynn.F90</code>: 0 <code>!$acc</code> lines; 0/22 per-step routines with OpenACC</summary>

| Routine | Kind | `!$acc` lines | `acc routine` |
|---|---|--:|:-:|
| `sf_mynn_init` (one-time) | subroutine | 0 |  |
| `sf_mynn_finalize` (one-time) | subroutine | 0 |  |
| `sf_mynn_run` | subroutine | 0 |  |
| `zilitinkevich_1995` | subroutine | 0 |  |
| `davis_etal_2008` | subroutine | 0 |  |
| `taylor_yelland_2001` | subroutine | 0 |  |
| `charnock_1955` | subroutine | 0 |  |
| `edson_etal_2013` | subroutine | 0 |  |
| `garratt_1992` | subroutine | 0 |  |
| `fairall_etal_2003` | subroutine | 0 |  |
| `fairall_etal_2014` | subroutine | 0 |  |
| `yang_2008` | subroutine | 0 |  |
| `andreas_2002` | subroutine | 0 |  |
| `psi_hogstrom_1996` | subroutine | 0 |  |
| `psi_dyerhicks` | subroutine | 0 |  |
| `psi_beljaars_holtslag_1991` | subroutine | 0 |  |
| `psi_zilitinkevich_esau_2007` | subroutine | 0 |  |
| `psi_businger_1971` | subroutine | 0 |  |
| `psi_suselj_sood_2010` | subroutine | 0 |  |
| `psi_cb2005` | subroutine | 0 |  |
| `li_etal_2010` | subroutine | 0 |  |
| `zolri` | function | 0 |  |
| `zolri2` | function | 0 |  |
| `zolrib` | function | 0 |  |
| `psi_init` (one-time) | subroutine | 0 |  |
| `psim_stable_full` (one-time) | function | 0 |  |
| `psih_stable_full` (one-time) | function | 0 |  |
| `psim_unstable_full` (one-time) | function | 0 |  |
| `psih_unstable_full` (one-time) | function | 0 |  |
| `psim_stable_full_gfs` (one-time) | function | 0 |  |
| `psih_stable_full_gfs` (one-time) | function | 0 |  |
| `psim_unstable_full_gfs` (one-time) | function | 0 |  |
| `psih_unstable_full_gfs` (one-time) | function | 0 |  |
| `psim_stable` (one-time) | function | 0 |  |
| `psih_stable` (one-time) | function | 0 |  |
| `psim_unstable` (one-time) | function | 0 |  |
| `psih_unstable` (one-time) | function | 0 |  |

</details>

## GPU ECT passes that cover the current files

- all5b: job 8389740, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- er: job 8390221, MMM-physics-gpu `394356d`, mesoscale_reference
- gpu_all: job 8389788, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- gpu_drv: job 8389141, MMM-physics-gpu `9cd7b50`, mesoscale_reference
- gpu_drv4: job 8389283, MMM-physics-gpu `c303167`, mesoscale_reference
- gpu_full: job 8389827, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- gpu_lw: job 8389641, MMM-physics-gpu `c303167`, mesoscale_reference
- gpu_main2: job 8391150, MMM-physics-gpu `540322c`, mesoscale_reference
- gpu_opt1: job 8390137, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- gpu_opt2: job 8390322, MMM-physics-gpu `394356d`, mesoscale_reference
- gpu_opt3: job 8390435, MMM-physics-gpu `394356d`, mesoscale_reference
- gpu_opt4: job 8390509, MMM-physics-gpu `394356d`, mesoscale_reference
- gpu_opt5: job 8390626, MMM-physics-gpu `540322c`, mesoscale_reference
- gpu_radopt1: job 8390853, MMM-physics-gpu `540322c`, mesoscale_reference
- gpu_radopt3: job 8390943, MMM-physics-gpu `540322c`, mesoscale_reference
- gpu_radopt4: job 8391085, MMM-physics-gpu `540322c`, mesoscale_reference
- gpu_safe3: job 8388813, MMM-physics-gpu `93d3bb7`, mesoscale_reference
- gw4: job 8390589, MMM-physics-gpu `540322c`, mesoscale_reference
- noahA: job 8390141, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- noahB3: job 8390337, MMM-physics-gpu `c0b1b86`, mesoscale_reference
- optcu: job 8390084, MMM-physics-gpu `1ed2b71`, mesoscale_reference
- prepost: job 8390102, MMM-physics-gpu `c0b1b86`, mesoscale_reference
