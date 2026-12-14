# Blueprint Museum

A growing digital museum of famous structures and machines, built in Blender and explorable in the browser. Every exhibit lets you turn the model, look inside it with an X-ray or a sliding cross-section, and read the story behind it.

**Visit:** https://blueplanet-ai.github.io/blueprint-museum/

## Models

| Model | Status | Folder |
| :--- | :--- | :--- |
| [Golden Gate Bridge](https://blueplanet-ai.github.io/blueprint-museum/models/golden-gate-bridge/) | Open: Explore, Inside, Timeline | [`models/golden-gate-bridge`](./models/golden-gate-bridge/) |
| Space Shuttle | In the workshop | [`models/space-shuttle`](./models/space-shuttle/) |
| Boeing 747, Artemis SLS and Orion, Great Pyramid, Eiffel Tower | Planned | [`models/`](./models/) |

## Working on the site

Needs Node.js 22.

```sh
npm install
npm run dev        # preview at http://localhost:4321/blueprint-museum/
npm run build      # build the site into dist/
```

- `models/<slug>/exhibit.md`: each exhibit's content. See [adding a model](./docs/adding-a-model.md).
- `src/site.config.ts`: the museum's name, description and categories.
- `src/scripts/viewer/`: the 3D viewer (Three.js) with its Explore, Inside and Timeline modes.
- `tools/prepare-assets.mjs`: copies renders and compresses models into `public/models/` before each build.

The site deploys to GitHub Pages from `main` through [GitHub Actions](./.github/workflows/deploy.yml).

## License

[MIT](./LICENSE).
