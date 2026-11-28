# Telegram Send

通过轻量命令和 agent skill 向 Telegram 会话发送文字、UTF-8 Markdown 或原始 MP4。需要 Linux、Python 3 和 `/usr/bin/curl`。

安装为 Codex skill，重启 agent 会话后即可发现：

```sh
git clone https://github.com/HyanCat/telegram-send-skill.git ~/.codex/skills/telegram-send
cd ~/.codex/skills/telegram-send
```

仓库根目录就是 skill 目录；其他支持 `SKILL.md` 的 agent 也可将其复制或克隆到对应的 skills 目录。

本人在私密终端创建配置：

```sh
python3 scripts/secure_config.py --config ~/.config/telegram-send/target.conf
```

根据提示输入 Bot token 和数字 chat ID。Bot 需要能向该会话发消息；脚本创建私有配置，不覆盖已有文件。不要将 token 和配置文件提交到仓库或写进日志。

发送消息：

```sh
printf '%s' '来自 Telegram Send 的消息' | python3 scripts/telegram_send.py --config ~/.config/telegram-send/target.conf
```

只有 Telegram 接口确认成功才报告已发送。若送达状态不明，请先查看会话再重试。该 CLI 不会自动配置任务事件触发。

发送摘要和 Markdown 附件，标准输入用作文件说明：

```sh
python3 scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/report.md < /path/to/summary.txt
```

只发附件时用 `</dev/null`。发送 Markdown 时，旧的位置参数也可作为文件说明。`--filename report.md` 可指定对外文件名，不暴露本地目录。发送前核对收件人的访问权限和附件内容及文件名。Multica 任务附件通过已认证的 CLI 下载。命令只传私有配置路径，凭据留在私有配置内。

| 输入 | 本 CLI 限制 |
| --- | --- |
| 文字 | 1–3500 个 UTF-16 单元，保留旧限制 |
| 文件说明 | 0–1024 个 UTF-16 单元，按纯文本发送 |
| Markdown 附件 | 非空普通 UTF-8 文件，无 NUL，最多 20 MiB |
| MP4 附件 | 非空普通文件，最多 50,000,000 字节，必须提供预期 SHA-256 |
| 对外文件名 | `.md`、`.markdown` 或 `.mp4`，最多 128 个 UTF-8 字节，只含字母、数字、空格和 `._()-`，不能以点开头或带首尾空白 |

说明长度按 UTF-16 保守计数（部分 emoji 算两个单元）。附件通过 multipart `sendDocument` 原样上传，类型为 `text/markdown` 或 `video/mp4`。工具拒绝末级符号链接、FIFO 和设备，校验和上传使用同一份不可修改的内存快照。 [Telegram Bot API](https://core.telegram.org/bots/api#senddocument)

用正式交付来源给出的 SHA-256，发送一条可下载的原始 MP4 文件消息。

```sh
python3 scripts/telegram_send.py --config /path/to/private/target.conf \
  --document /path/to/final.mp4 --sha256 "$expected_sha256" < /dev/null
```

短说明可用 UTF-8 从 stdin 传入。MP4 的退出码 `0` 返回已验证的 JSON 回执，包含消息 ID、文件名、字节数和 SHA-256。`1` 为明确拒绝，`2` 为未发送，`3` 为结果未知。MP4 和已经单独发送的验收文字各自记录回执。

摘要与文件作为同一条文档消息发送，每次最多一个请求。文字或 Markdown 的退出码 `0` 表示 Telegram 已接受且回执匹配，`2` 表示本地校验失败。`1` 会在 stderr 区分明确拒绝、curl 无法启动或送达未知。超时、断连、响应损坏、服务端错误和回执不匹配都按未知处理。明确的 HTTP 4xx 拒绝只显示状态码。

所有失败均不自动重发。一次请求内部没有“摘要已发、附件失败”的两个发送阶段；如果此前通过独立调用已发送某些内容，应保留其已确认结果，不要整组重发。未知时先查看会话，明确获准后再人工决定重试，禁止通过 `getUpdates` 确认。工具不提供持久去重记录，勿并发或重复派发同一内容。也不修改现有机器人或后台规则。

隔离测试需要 Linux、Python 标准库、curl 和 OpenSSL：

```sh
python3 -I -m unittest discover -s scripts -p 'test_*.py' -v
```

测试仅创建合成配置和文件，模拟错误，并用真实 curl 连接 `127.0.0.1` 的临时 HTTPS 服务；不加载用户配置、不访问 Telegram。真实 Telegram 文件发送须另行获得确认并验证。
