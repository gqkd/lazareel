# Share reels from Android with HTTP Shortcuts

From the share menu of Instagram or YouTube, one tap sends the link to lazareel: the [HTTP Shortcuts](https://http-shortcuts.rmy.ch/) app (free, open source) creates an Issue in your vault repository with the label you pick from a menu. lazareel finds it at the next run.

The phone talks only to GitHub, never to your PC, so it works from anywhere.

## 1. A token that can only write Issues of the vault

On GitHub: **Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token**.

- **Repository access:** *Only select repositories*, then your vault repository (for example `your-user/lazareel-vault`).
- **Permissions:** under repository permissions, **Issues: Read and write**. GitHub adds *Metadata: Read-only* by itself. Nothing else.
- **Expiration:** pick one (a year is reasonable) and put a reminder in your calendar.

Copy the token: GitHub shows it only once. It stays on the phone; lazareel never needs it (on the PC it uses `gh`). If you lose the phone, delete the token on the same GitHub page.

## 2. Variables in HTTP Shortcuts

Install HTTP Shortcuts (Play Store or F-Droid), open **Variables** and create three global variables:

| Name | Type | Settings |
|---|---|---|
| `link` | Text Input | In the advanced settings enable **Allow Receiving Value from Share Dialog** (value: the text). |
| `label` | Multiple Choice Selection | One option per label of your `config.yaml`, value = label name: `training`, `azienda`, `da-provare`, `altro`. The option labels can be friendlier text. |
| `ghtoken` | Static Variable | The token from step 1. |

## 3. The shortcut

Create a shortcut with **Import from cURL** and paste this, with your own repository in the URL:

```
curl -X POST "https://api.github.com/repos/your-user/lazareel-vault/issues" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "reel", "body": "LINK\n\nlabel: LABEL", "labels": ["LABEL"]}'
```

Then, in the imported shortcut, replace the three placeholders with the variables using the **{ }** button next to each field:

- `TOKEN` in the Authorization header → `ghtoken`;
- `LINK` in the body → `link`;
- both `LABEL` in the body → `label`.

Why the label appears twice: GitHub silently drops the labels of a new Issue when the token is not allowed to set them. The `label: ...` line in the body is the fallback that lazareel reads in that case.

Optional:

- In the response handling, show a short success message (for example "Sent to lazareel") and show the error on failure.
- On Android 11 or newer, enable the shortcut as a **Direct Share** target in its *Trigger & Execution Settings*, so it appears at the top of the share sheet.

## 4. Check it once

1. In Instagram or YouTube, tap **Share**, choose HTTP Shortcuts (or the Direct Share entry), pick a label.
2. Open the vault repository on GitHub: a new Issue `reel` should be there, with the link in the body.
3. Look at its labels. If the label is there, everything works. If it is missing, GitHub dropped it: lazareel still uses the `label:` line, so nothing is lost; only the label column on GitHub stays empty for those Issues.
4. At the next run (or `lazareel run`), lazareel downloads the video, writes the report, comments on the Issue with the link to it and closes it.

## Notes

- Instagram and YouTube share only the link, which is what lazareel needs. If another app shares a long text with quotes in it, GitHub may refuse the request (the JSON body breaks); the shortcut then shows the error.
- Only Issues opened by the vault owner (or by the GitHub users listed in `vault.allowed_authors`) are processed. Issues created with your token count as yours.
- Links that are neither Instagram nor YouTube get a comment and the `failed` label instead of a report.
