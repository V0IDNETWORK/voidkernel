# VOIDKERNEL portal design

The portal is an isolated application for the VOID OS and VOIDKERNEL product tracks. It belongs to the V0IDNETWORK family and links back to the existing `voidnetwork.ir` research site. The existing `../site/` remains the offline export used by the OS packager.

## Direction

A digital research lab: a black chrome 3D kernel sits inside an interactive display beside oversized, tightly set typography. Visitors can inspect its metal and wireframe views, explore an interactive desktop concept, and discover the actual repository and tools as dimensional objects. The parent site's near-black and chartreuse identity connects the portal to the wider network, while its sculpture and product typography give VOIDKERNEL a distinct presence.

- Obsidian `#0b0b0b`: the main background, aligned with `voidnetwork.ir`.
- Graphite `#121510`: panels and raised controls.
- Signal lime `#d8ff42`: primary actions, selected states, and the network identity, aligned with `voidnetwork.ir`.
- Ultraviolet `#b6a1ff`: supporting accents with clear contrast.
- Chalk `#f2f4ec`: primary text.
- Mist `#a2a89c`: secondary text.
- Space Grotesk Variable for the English interface; Vazirmatn Variable for the complete Persian interface. Both are served locally.

The hero uses an asymmetric text/object split. Sections below include a desktop preview, varied feature grid, an open source lab, developer resources, and a clear download panel. The narrow network bar establishes the relationship with the parent site. The supplied metallic VOID artwork is bundled locally and rendered by `NetworkBrand`, including compact and emblem variants, to keep the V0IDNETWORK identity consistent. On mobile the model follows the primary action, navigation becomes a menu, and every important action remains available. The interface keeps a coherent dark theme with clear violet secondary accents and readable text.

The green/black palette is intentional for the user's explicitly cyber brief. Avoid generic decoration: no gradient text, no decorative fake telemetry, no wallet integration that lacks a product purpose, and no claim that an unreleased OS is Stable.

## Behavior

Real-time Three.js geometry responds to pointer interaction. `CoreStage` exposes native metal/wireframe selection buttons and a pause control. The scene loads separately from the interface, uses a still SVG fallback when WebGL is unavailable, and supports reduced motion. Space Grotesk and Vazirmatn are bundled locally. The optional browser desktop is clearly labeled an interface preview; its terminal implements only documented preview commands inside the browser.

The open source lab turns the real VOIDKERNEL repository into a source volume and the VPM, VPK, and local build tools into a terminal, package stack, and build board. These are CSS 3D objects with optional fine-pointer tilt, rather than additional WebGL scenes. Native All / Repository / Tools filters update the visible items and an accessible item count. Every object and source path links to its actual GitHub repository or file; no additional repositories or popularity metrics are implied. The grid moves from four columns to two and then one, and touch and keyboard visitors can use the same links and filters. Reduced motion removes the pointer tilt and transitions.

Downloads show actual GitHub Releases metadata and uploaded files, with separate research-kernel and desktop tracks and architecture filters. The available bootstrap prerelease remains labeled experimental; the Desktop ISO has its own pending state. A failed live check presents the saved release snapshot with its original check date and an explicit retry. `ReleaseDownloads.jsx` and its component stylesheet own these states.

Dialogs trap focus, close on Escape, and return focus. Language selection changes the complete interface and document direction. English and Persian layouts adapt from narrow phones to wide desktops. Original-document links open the curated local Markdown snapshots, so unpublished repository changes do not cause broken GitHub links.

The maker section places the supplied V0IDNETWORK artwork and bilingual research introduction beside two featured website links, `zemx.ir` and `wembo.ir`, and the directory of 12 original profiles. Its 14 links retain the supplied destinations; the featured sites use distinct geometric lime and violet monograms without making claims about their products. The introduction stacks above the links on phones; at the narrowest widths, links form one column. Lime icons identify actions, violet highlights the research principles, and neutral text carries the description. Handles and addresses retain left-to-right ordering inside Persian content. The visible فارسی / English control preserves the chosen language, with browser-language detection for first visits.

`src/styles.css` owns the base styles and design tokens, while `src/experience.css` owns the main visual refinement and responsive experience. The brand, maker, open source lab, and release panels each have a component stylesheet. These boundaries keep identity and interaction changes local to the portal.

## Hosting identity

The canonical production address is `https://voidnetwork.ir/os/`; the optional `https://os.voidnetwork.ir/` host requires DNS and TLS before activation. The build uses relative asset paths for both. Node and Vercel share the same release-data contract. The inspected host uses a Docker reverse proxy and a private Node listener. Release artifacts, backup locations, and actual public verification belong in the deployment evidence; configured addresses alone are not verification.

## Figma handoff

No Figma connection or input frame was supplied. This document and the CSS custom properties are the editable design specification; the portal must not claim to have been synced to a Figma file.
