# Document image assets

This skill owns these files. Use the document image syntax in this skill’s entrypoint and templates. kumu has its own image and asset guidance; it does not read these files automatically.

- [slides-image-001] Prefer a public image URL when its terms permit the intended use. Keep source and license records for downloaded files.
- [slides-image-002] Keep reusable file-only assets here. Material-specific screenshots and diagrams belong with that material. Preserve product-logo proportions and colors; trademark permissions are separate from the file license.
- [slides-image-003] The pi mark comes from https://pi.dev/favicon.svg. Trademark terms are not stated; use it only to identify the product.
- [slides-image-004] The T3 Code mark comes from https://raw.githubusercontent.com/pingdotgg/t3code/main/assets/prod/black-universal-1024.png. The repository is MIT; trademark terms are not stated. Use it only to identify the product.

Do not send customer diagrams to third-party diagram-rendering URLs. `docs.py` renders Mermaid locally (docs-write-011). Google Cloud artwork from the sources below is preferred over older icon sets.

## Files in this folder

| Folder | Content | Source | Date obtained | Allowed use, and whether it can go outside the company |
|---|---|---|---|---|
| `gcp/` | Icons of the main Google Cloud products (4 colors, 512 px PNG and SVG). 22 of them, including `bigquery`, `cloud-storage`, `vertex-ai`, `looker`, `gke`, `cloud-run` | Core product icons from [Google Cloud icons](https://cloud.google.com/icons) (https://services.google.com/fh/files/misc/core-products-icons.zip) | 2026-10-08 | May be used in architecture diagrams and technical documents. Do not make it look like Google endorses it ([Brand Resource Center](https://about.google/brand-resource-center/guidance/)). Can go outside the company |
| `gcp/category/` | Category icons (2 colors) for products other than the main ones. 27 of them, including `data-analytics`, `databases`, `ai-machine-learning`, `storage` | Product category icons from the same page (https://services.google.com/fh/files/misc/category-icons.zip). The mapping of products to icons is at https://services.google.com/fh/files/misc/google-cloud-product-icons.pdf | 2026-10-08 | Same as above |
