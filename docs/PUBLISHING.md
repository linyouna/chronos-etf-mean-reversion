# Publish the project

### Repository name

`chronos-etf-mean-reversion`

### GitHub description

Research preprint and reproducible backtest of Chronos-Bolt-Tiny as an entry filter for mean-reversion strategies on Chinese and U.S. equity ETFs.

### Topics

`chronos` · `time-series` · `mean-reversion` · `etf` · `backtesting` · `reproducible-research`

### Upload

In GitHub Desktop, add the prepared local project folder and select **Publish repository**. The `main` branch already contains the initial project commit.

For the command-line route, create an empty GitHub repository and run the following from the prepared local project directory:

```sh
git remote add origin https://github.com/YOUR-ACCOUNT/chronos-etf-mean-reversion.git
git push -u origin main
```

To restore the committed project from the Git bundle, run `git clone --origin bundle chronos-etf-mean-reversion.bundle chronos-etf-mean-reversion` from a directory containing the bundle. Then run the upload commands in the cloned directory.

The source ZIP is for uploading files through the GitHub website. Extract it and upload the contents of the project folder. Keep the separate local market-data archive outside the repository.

The manuscript contains a research-preprint author placeholder. Set author and affiliation details in `paper/main.tex` and update `paper/preprint.pdf` when those details are ready.

[Official GitHub import instructions](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)
