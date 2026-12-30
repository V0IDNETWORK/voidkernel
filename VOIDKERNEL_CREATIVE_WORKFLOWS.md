# Creative and everyday workflows

Status: research/design; there is no native browser, media stack, document
viewer, office suite or creative application yet.

Everyday scope includes a graphical file manager, browser, PDFs/documents,
office workflows, email/messaging, audio/video/image playback, printing,
Bluetooth peripherals, external displays, file/cloud sharing, backup/restore,
notifications, user accounts, accessibility and multilingual/Persian RTL UI.
Build these as user packages and service clients over a minimal shared core.
No ordinary action should require knowledge of kernel internals or a shell.

Creative scope adds image/vector/video/audio editing, 3D/animation, screen
capture/streaming, color management and GPU rendering. Dependencies include
robust filesystems and large-file I/O, media buffers with timestamps, audio
clock/latency control, GPU memory/fences, font shaping and color profiles.
Microphone/camera/screen capture are distinct permission grants. Complex
document/codec parsers run in bounded isolated processes.

Prioritize a small native image/document viewer and software audio path after
protected userspace and storage are correct. Port libraries only after license
and runtime dependency review; codecs may have distribution/patent constraints
that depend on jurisdiction and must be evaluated before release. Major
proprietary creative applications require vendor/runtime support and cannot
be inferred from PE or ELF recognition.

Acceptance includes corrupt-media handling, crash recovery, sample accuracy,
audio underruns, AV sync, export correctness, color test images, font/RTL
layout, screen-reader workflows, GPU reset recovery and resource pressure
without corrupting user data.
