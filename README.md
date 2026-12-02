# Dot Plymouth Theme

The Dot boot splash (Plymouth) and boot menu (GRUB) themes.

`dot-logo` is the splash: the Dot logo fades in at the centre of a black screen, with a thin
progress bar under it while the system starts or installs updates (shutting down shows the logo
alone). It also asks for a disk password when there is one. The images are drawn by
`tools/make-assets.py` from the white halftone ring of the logo, at twice the size they are
shown at; `dot-logo/dot-logo.script` scales them to the screen.

```sh
tools/make-assets.py path/to/dot-logo-white.svg     # rewrites the PNG files in dot-logo/
```

`dot-text` is a text-only splash; `grub/dot` is the boot menu theme.

## License

This project has been licensed by GPLv3. The Dot logo in `dot-logo/logo.png` is covered by the
Dot name and logo terms (see `NOTICE.md`).
