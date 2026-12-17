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
- **Reading (revised after code review):** a reader thread reads every 2 s while a dashboard
  is open and stops when none has asked for 10 s; every client shares its latest reading, so a
  slow or hung tool never holds up a stats frame. It reads every working source and keeps the
  busiest (integrated and discrete GPUs both count). A source that fails or finds nothing is
  skipped for 60 s, so a machine without a GPU doesn't re-run a failing command every 2 s. A
  runtime-suspended GPU (`power/runtime_status` is `suspended` or `suspending`; `unsupported`
  and `error` mean always on) counts as 0 and isn't read or queried, so polling never wakes a
  laptop's sleeping discrete GPU. Known trade-off: reading an awake discrete GPU counts as use,
  so it can stay awake while a dashboard is open (SimpleAdmin runs on demand, so this lasts only
  while someone watches). A cold reader's first caller waits until the first reading is done
  (at most 6 s), so a one-off `GET /api/stats` gets a value on a slow `nvidia-smi`; other
  callers never wait, and the server reads the GPU before taking its stats lock. With some
  NVIDIA cards asleep, each awake card is asked alone (`-i` with one PCI bus ID from sysfs, a
  form every version accepts); if none answers (a container that sees only some of the host's
  cards), the plain query is used. Not yet checked on real Linux GPU hardware: only on macOS and with fixtures. Commands run as argument
  lists with absolute paths: `ioreg` with a 2 s timeout, `nvidia-smi` 5 s (it can be slow
  without persistence mode).
- **UI:** the third chart card is **GPU**, "% busy, last 5 minutes", a line chart in the same
  style as CPU and memory. While every frame so far has `gpu_pct: null` the card shows an empty
  state: "GPU usage isn't available on this machine", with a line on why (no supported GPU, or
  one that needs administrator rights to read).

## Left to the builder

Parsing details, the empty-state icon, and where the probe lives in `40-stats.py`.
