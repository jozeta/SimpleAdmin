# GPU card on the dashboard (short design)

Date: 2026-12-17. Status: approved. Extends the dashboard of
`2026-12-17-simpleadmin-design.md`.

## Intent

A general overview of how busy the graphics processor is, next to CPU and memory. Usage only:
no GPU memory, temperatures or per-process numbers. It replaces the Disks line chart; the
"Fullest disk" tile stays, so disk space is still visible.

## Approaches

1. **A `gpu_pct` field in the existing stats frame, read with tools the system already has**
   (chosen). Same path as CPU and memory, no new endpoint, no dependencies.
2. A separate GPU endpoint polled by the page: a second API and timer for no gain.
3. Vendor libraries (NVML and similar): breaks "no extra installations".

## Design

- **API:** every stats frame (`GET /api/stats`, `WS /ws/stats`) gains `gpu_pct`: a number
  0–100, or `null` when this machine's GPU usage can't be read. With several GPUs it is the
  busiest one. `disks` stays in the frame (the tile uses it). Both backends send it.
- **Sources, all readable without admin rights:**
  - macOS: `/usr/sbin/ioreg -r -d 1 -w 0 -c IOAccelerator`, `"Device Utilization %"` in
    `PerformanceStatistics` (about 30 ms per read).
  - Linux, AMD and other drivers with it: `/sys/class/drm/card*/device/gpu_busy_percent`.
  - Linux, NVIDIA: `/usr/bin/nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits`,
    only if that file exists (absolute path, never a PATH lookup).
  - Windows: the `GPU Engine` performance counters, summed per adapter, busiest adapter. Built
    with the Windows backend (plan task 7); the contract suite pins the field for both.
  - Anything else (Intel on Linux, no GPU, a VM): `null`.
- **Probing:** the sampler finds a working source on its first sample and remembers it. When
  none works it stops trying, so a machine without a GPU never re-runs a failing command every
  2 s. Commands run as argument lists with a 2 s timeout; any failure gives `null` for that
  frame.
- **UI:** the third chart card is **GPU**, "% busy, last 5 minutes", a line chart in the same
  style as CPU and memory. While every frame so far has `gpu_pct: null` the card shows an empty
  state: "GPU usage isn't available on this machine", with a line on why (no supported GPU, or
  one that needs administrator rights to read).

## Left to the builder

Parsing details, the empty-state icon, and where the probe lives in `40-stats.py`.
