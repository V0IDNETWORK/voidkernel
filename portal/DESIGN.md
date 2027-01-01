# VOIDKERNEL portal design

The portal is an isolated application for the VOID OS and VOIDKERNEL product tracks. It belongs to the V0IDNETWORK family and links back to the existing `voidnetwork.ir` research site. The existing `../site/` remains the offline export used by the OS packager.

## Direction

A cyber observatory: a black chrome 3D kernel suspended beside oversized, tightly set typography. An interactive desktop concept lets visitors explore before reading. The surrounding page gives the core room to remain the memorable element. The parent site's near-black and chartreuse identity connects the portal to the wider network, while its 3D sculpture and product typography give VOIDKERNEL a distinct presence.

- Obsidian `#0b0b0b`: the main background, aligned with `voidnetwork.ir`.
- Graphite `#121510`: panels and raised controls.
- Signal lime `#d8ff42`: primary actions, selected states, and the network identity, aligned with `voidnetwork.ir`.
- Ultraviolet `#b6a1ff`: supporting accents with clear contrast.
- Chalk `#f2f4ec`: primary text.
- Mist `#a2a89c`: secondary text.
- Space Grotesk Variable for the English interface; Vazirmatn Variable for the complete Persian interface. Both are served locally.

The hero uses an asymmetric text/object split. Sections below move from a desktop preview to a varied feature grid, developer resources, and one clear download panel. The narrow network bar establishes the relationship with the parent site. On mobile the model follows the primary action, navigation becomes a menu, and every important action remains available. The interface keeps a coherent dark theme with clear violet secondary accents and readable text.

The green/black palette is intentional for the user's explicitly cyber brief. Avoid generic decoration: no gradient text, no decorative fake telemetry, no wallet integration that lacks a product purpose, and no claim that an unreleased OS is Stable.

## Behavior

Real-time Three.js geometry responds to pointer interaction. The scene loads separately from the interface, uses a still SVG fallback when WebGL is unavailable, and supports pausing and reduced motion. Space Grotesk and Vazirmatn are bundled locally. The optional browser desktop is clearly labeled an interface preview; its terminal implements only documented preview commands inside the browser.

Downloads show actual GitHub Releases metadata and uploaded files, with separate research-kernel and desktop tracks and architecture filters. The available bootstrap prerelease remains labeled experimental; the Desktop ISO has its own pending state. A failed live check presents the saved release snapshot with its original check date and an explicit retry. `ReleaseDownloads.jsx` and its component stylesheet own these states.

Dialogs trap focus, close on Escape, and return focus. Language selection changes the complete interface and document direction. English and Persian layouts adapt from narrow phones to wide desktops. Original-document links open the curated local Markdown snapshots, so unpublished repository changes do not cause broken GitHub links.

## Hosting identity

The canonical target is `https://os.voidnetwork.ir/`; the alternate mount is `https://voidnetwork.ir/os/`. The build uses relative asset paths for both. Node and Vercel share the same release-data contract. These configured targets do not imply that deployment or DNS/TLS verification has happened; application code and prepared deployment templates remain reviewable before server access.

## Figma handoff

No Figma connection or input frame was supplied. This document and the CSS custom properties are the editable design specification; the portal must not claim to have been synced to a Figma file.
