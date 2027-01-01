# GNOME defaults and coherent desktop styling

Date investigated: 2027-01-01. Version: unversioned documentation snapshot.
Sources: GNOME administration and HIG. Type: official-documentation.
Architecture: x86_64 integration; settings concepts architecture-independent.

## Scope

System defaults and coherent presentation, not every Shell API or a tested
migration from Plasma.

## Findings

GNOME documents user profiles with system dconf databases, administrator keyfiles
and `dconf update`. Profile changes require a fresh login. HIG styling guidance
covers consistent light/dark presentation and system-style preferences.

## Implementation

In-progress `distro/void_app_launchers.py` stages a profile, defaults and database
update. Validate values against the actual installed schemas and fresh users.
Defaults must not accidentally become locked preferences.

## Compatibility

README and RC5 concern Plasma/KWin, not GDM/Mutter/Shell. Do not transfer old test
results to GNOME or assume KDE effects work there. Test schemas/extensions against
the selected GNOME version. Firefox and Tor Browser require separate profiles.

## Security

Live autologin must not survive into installed users. Do not grant arbitrary root
commands to custom controls. Disable automatic removable-media actions in Live
mode and test actual mounting separately from settings files.

## Licensing

No GNOME theme code, artwork or documentation text was imported. Review selected
fonts and original branding independently before redistribution.

## Recommendations

Use supported settings and native controls with dark near-black surfaces, bright
accessible blue/cyan accents, reduced motion and keyboard navigation. Boot-test
GNOME before advertising it as verified.

## Unresolved questions

Exact staged GNOME version, GDM login, Telegram notifications, installed Tor Browser,
Persian glyph coverage and screen reader behavior remain unverified here.

## References

- https://help.gnome.org/admin/system-admin-guide/stable/dconf-custom-defaults.html.en
- https://developer.gnome.org/hig/guidelines/ui-styling.html
