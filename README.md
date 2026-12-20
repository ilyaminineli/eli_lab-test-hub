# ELI_LAB — Motion Identity Study 002

A standalone, vector-first logo animation playground built from the original ELI_LAB SVG mark.

## Preview

Once GitHub Pages has been enabled for this repository, the preview is published at:

**https://ilyaminineli.github.io/eli_lab-test-hub/**

## One-time GitHub Pages setup

The repository's connected GitHub automation can push source files and workflows, but it cannot create the Pages site through the API. Enable it once in the repository settings:

1. Open **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Save the setting.
4. Open **Actions → Deploy motion preview** and rerun the latest workflow if it has not started automatically.

After that, pushes to `main` deploy the static site automatically.

## Motion playground

- **Vector lock** — six mark components converge and register.
- **Trace / reveal** — vector contours draw before the solid mark appears.
- **Phase shift** — offset registrations collapse into the original.
- **Signal drift** — a restrained continuous holding state.

Tempo, displacement and mark colour are adjustable. The page respects `prefers-reduced-motion`.

## Source assets

- `assets/logo/source/eli_lab-logo.svg` — supplied original combined mark.
- `assets/logo/parts/0.svg` through `5.svg` — supplied separate vector elements.
- `index.html` — self-contained preview; the animation uses inline SVG paths to avoid runtime asset loading.

The combined source SVG is retained as supplied. The six component files keep the original viewBox and exact path data; redundant nested namespace declarations in the standalone component wrappers are normalized away. The preview's animated paths are exact copies of those six path data strings.
