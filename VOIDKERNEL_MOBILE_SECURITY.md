# Mobile security

Status: designed; no app sandbox, lock screen, radio stack, keystore or
encrypted storage is implemented yet. Inherits [core security model](VOIDKERNEL_SECURITY_MODEL.md).

Each installed package has a unique principal and isolated private storage,
address space and handle table. Manifest requests are not grants. Camera,
microphone, contacts, precise location, sensors, local networking, Bluetooth
and cellular interfaces require scoped brokered permissions with revocation,
foreground/background rules and visible indicators where appropriate.

The lock screen is a separate trusted input/surface domain. Normal apps and
accessibility clients cannot read unlock input or draw over authorization
prompts. Notifications can redact sensitive content when locked. Rate limits
and secure credential verification must work without model/AI assistance.

Radio/baseband and vendor firmware are separate trust domains. Constrain DMA
with IOMMU mappings where supported; otherwise document the device's weaker
isolation. Camera/media decoders and complex vendor parsers run in disposable
services. Shared buffers carry explicit rights and synchronization ownership.

Updates use authenticated metadata, version constraints and power-loss-safe
slots or an equivalent transaction. A verified boot/recovery plan must state
key ownership and revocation and preserve the owner's ability to recover.
Device encryption needs secure entropy, key derivation through established
libraries, bounded unlock attempts and a clear lost-key recovery policy.
Unlocking a vendor bootloader may alter the trust chain and must be evaluated
for the exact device.

AI is an optional unprivileged app/service with no direct package, radio,
keystore or kernel authority. Sensitive actions pass through the same explicit
authorization broker as any app. Test denial, revocation, stale handles,
crashing services, locked state, update failure and lost power.
