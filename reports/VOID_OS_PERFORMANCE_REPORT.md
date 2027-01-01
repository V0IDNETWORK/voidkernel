# Performance evidence and limitations

2027-01-01. No new installed OS or GNOME boot/login/idle-RAM/CPU/battery benchmark
was taken. The historical ISO's short 2 GiB VM boot observation does not establish
the requested minimum hardware target or repeatable performance improvement.

One offscreen target Qt render populated 15,676 real cached package rows in
0.2284 seconds on this host. This is a single developer UI sample, not an OS
benchmark or a guarantee for slower hardware. Raw scope/timing:
`build/app-center-render-20270101.log`. Unit suite durations are test runtime only.

No extra resident service or automatic background package/index job was added.
Capacity planning is based on actual file bytes plus conservative reservations,
not claimed disk compression results. Controlled cold/warm boots, responsiveness,
memory-pressure, application launches, network, suspend and sustained stability
measurements on representative current images remain required.
