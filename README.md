# APEIRIA Project Page

Static GitHub Pages project page for:

> Distilling Neuro-Symbolic Programs into 3D Multi-modal LLMs

Open `index.html` directly or publish this `project-page/` directory as the GitHub Pages source.

## Canvas beta

Use the Page / Canvas switch to move between the article and the research canvas at `beta/`. The article's left outline follows the current section on wide screens. Drag to pan, pinch or Ctrl+scroll to zoom, and click a section to read it. Press 0 to fit the canvas.

Select **Explore stages** on the training figure to compare the three stages in the same scene, or link directly to [the expanded curriculum](https://matthewdm0816.github.io/Apeiria_Open/beta/#curriculum). On desktop, hover over a stage to match it to its illustration and press Escape to restore the previous view. On smaller screens, tap a stage to read its example.

After editing the page content or the stage illustrations in `beta/curriculum.svg`, run `python tools/build_canvas.py` with Beautiful Soup 4 installed. The script rebuilds `beta/index.html` from the page's text, figures, reasoning trace, and results. The canvas uses the same theme and resources as the article.

## Files

- `index.html`: page markup
- `styles.css`: visual system and CSS-only peek animation
- `script.js`: active nav and BibTeX copy interaction
- `assets/`: paper figures rendered from the LaTeX figures
- `favicon.ico`: favicon generated from `assets/icon_large.png`
- `assets/apeiria-peek-upper.*`: subtle character peek asset derived from the APEIRIA portrait set

## Portrait Placeholder

The hero still uses a minimal CSS placeholder motif. The actual APEIRIA portrait
is used as a quieter hover/scroll side-peek in the modularity section.

## PDF

The compiled manuscript is included at `assets/paper.pdf` and linked from the
hero section.
