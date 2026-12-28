# log-agent-counts

Count requests from self-identified AI crawlers, search bots and other automated clients in **Nginx and Apache Combined access logs**. One Python script reads a file or standard input, one line at a time. It runs offline and prints only totals.

## Try it in a minute

Use Python 3.9 or newer. There are no packages to install.

```sh
git clone https://github.com/ralihachev/log-agent-counts.git
cd log-agent-counts
python3 log_agents.py example.txt
```

The [sample](example.txt) contains eight synthetic requests. Three have recognizable labels, one each for GPTBot, Googlebot and curl.

```text
parsed                8
skipped               0
ai                    1
search                1
other                 1
unknown               4
missing               1
recognized            3
recognized_percent    37.5
```

**37.5% of the requests carried a known automation label.** Four user agents were unrecognized and one was missing. Any of those five could be automated too.

## Check your own logs

```sh
python3 log_agents.py /var/log/nginx/access.log
gzip -dc access.log.1.gz | python3 log_agents.py --json
```

Use a log you have permission to read. Keep real logs out of the repository and issue reports. To report a parsing issue, start from the synthetic example and reproduce the field layout there.

For a script or dashboard, `--json` emits one object. If you have jq installed, you can extract just the percentage.

```sh
python3 log_agents.py --json example.txt | jq '.recognized_percent'
```

## Read the results

The parser looks at the final quoted user-agent field. A request to `/Googlebot` or a referrer containing `GPTBot` has no effect on classification. Each parsed request counts once, including assets and repeated requests.

| Field | What it counts |
| --- | --- |
| `ai` | AI clients such as GPTBot, ChatGPT-User, ClaudeBot and PerplexityBot |
| `search` | Search crawlers such as Googlebot, bingbot and DuckDuckBot |
| `other` | Other recognizable clients such as curl, wget, Slackbot and python-requests |
| `unknown` | A user agent that matches none of the rules |
| `missing` | A blank user agent or a dash |
| `skipped` | Rows outside the supported Combined layout, including custom trailing fields |

Rules are case-insensitive. If several groups match, the first wins in the order shown. See [the full list](log_agents.py) before comparing sources. Anyone can change a user-agent string. These counts cannot establish a client's identity or how many people visited a site.

`recognized` adds the first three groups. `recognized_percent` divides that count by all parsed requests, including missing agents. Skipped rows stay outside the calculation. Check the skipped count before trusting the percentage.

The exit code is `0` for at least one parsed request, `1` for no parseable requests (the JSON percentage is `null`), or `2` for an input or usage error.

## Browser version

I also maintain [Yardlight’s free browser checker](https://yardlight.keepyard.dev/free-tools/bot-traffic-checker?ref=github-log-agents). Try the built-in sample or paste a redacted excerpt. The browser and command-line versions can have different rule lists. The script runs independently of Yardlight.

## Tests and licence

Run `python3 -B -m unittest -v` from the repository root. Released under the [MIT licence](LICENSE).
