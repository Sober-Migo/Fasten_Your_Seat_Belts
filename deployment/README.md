# Deployment

## Public portfolio

`site/` is the static, customer-facing portfolio. The workflow at
`.github/workflows/deploy-portfolio.yml` publishes it to GitHub Pages at
`https://sober-migo.github.io/Fasten_Your_Seat_Belts/` when changes are pushed
to `main`. The repository must have GitHub Pages enabled with GitHub Actions
as its build source.

## Interactive demos

The Gradio app is hosted in the public Hugging Face Space
[`Sober-Migo/fasten-your-seat-belts-ai`](https://huggingface.co/spaces/Sober-Migo/fasten-your-seat-belts-ai).
Its current ZeroGPU configuration is intended to keep inference available on
the free tier. Free capacity may sleep while idle and is not an uptime SLA.
Only apparel-image inference requests ZeroGPU; the other product demos run on
CPU. Visitors may be subject to Hugging Face's ZeroGPU quota.

To assemble the runtime-only Space files without copying raw Kaggle data or the
workspace virtual environment:

```bash
python deployment/build_hf_space_bundle.py --output /tmp/fasten-seatbelts-space
```

Upload that directory to the existing Space with the Hugging Face CLI using
the `space` repository type. The bundle contains app logic, trained artifacts,
sample images, and the small SQL fixture; training datasets remain in the
GitHub repository's ignored `data/kaggle/` directory.
