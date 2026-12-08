# 从网络更新 SPIOS

板子已经能进入 SPIOS 并且可以联网时使用。只有服务器上的版本**高于正在运行的 SPIOS**时才会更新。同版重装请用[本地 OTA](local-ota.md)。本地和网络更新都拒绝降级。

## 1. 操作者：在板上更新

1. 在 **Settings** 中接好以太网或连上 WLAN。确认 **Settings → Date & time** 中的时间正确，否则 HTTPS 证书校验会失败。
2. 点 **System info → About SPIOS → Update SPIOS → Network update**。
3. 显示 **SPIOS is up to date**：服务器上没有更高的版本，流程结束。
4. 发现新版时，等板子下载并检查镜像。在 **Update SPIOS firmware?** 页核对板型、目标版本和 `Partitions`。默认构建写入 `user, fip, bl2`，并清除已保存的 U-Boot env。
5. 点 **Write firmware to SPI flash**，保持供电，等出现 **SPIOS update verified**。然后重启，按[冷启动检查](README.md#写入后的冷启动检查)核对版本。

**从 SD 卡启动时要注意：** 界面比较的是 SD 卡上 SPIOS 的版本，不是板载 Flash 里的版本。例如卡和服务器都是 RC42，而 Flash 里还是 RC41，界面也会显示 **SPIOS is up to date**。这种情况请用[本地 OTA](local-ota.md) 把卡上的同版包写进 Flash。

### 从现有 RC42 验证 GitHub OTA

1. 在 [RC43 测试 Release](https://github.com/Dangku/spios/releases/tag/v1.0-rc43) 下载本板的 `spios-<板型>-v1.0-rc42-github-ota-test-sdboot.tar.gz` 和 `SHA256SUMS`，在下载目录运行 `sha256sum -c --ignore-missing SHA256SUMS`。解包到空目录，进入该目录运行 `sha256sum -c SHA256SUMS`。现有板载 RC42 使用 Drive。这个专用 SD 包运行版本号为 RC42 的 GitHub 客户端。
2. 取第一分区为 FAT32 的空白测试卡。已有 RC42 且 U-Boot 能从 SD 启动的板，只需将包内的 `boot.scr`、`.itb` 按原名复制到分区根目录。插卡启动，在 **About SPIOS** 确认 RC42。调试串口应显示 `SPIOS SD test: loading spios-…-v1.0-rc42.itb`。
3. 公开的 `Dangku/spios` 可匿名检查更新。使用默认源时，将板型 `.url` 和 `spios-update.netrc` 留在电脑上；如果它们都在单独的配置 U 盘里，拔掉该盘即可。保留正在启动的测试 SD 卡。
4. 按上节进入 **Network update**。RC43 是最新测试版时，应看到 **v1.0-rc42 to v1.0-rc43**。核对板型后确认写入，等 **SPIOS update verified**。关机拔掉测试 SD 卡，按冷启动步骤进入板载 RC43。在 **About SPIOS** 核对版本，再次检查更新，应显示 **SPIOS is up to date**。

### 板子从哪里下载

| 优先级 | 来源 | 说明 |
| --- | --- | --- |
| 1 | 盘上的 `spios-update-bpi-ai2h.url` 或 `spios-update-bpi-ai2n.url` | 一行 FTP、HTTPS 目录或公开 Drive 文件夹地址。同板只放一份；如需认证，将 `spios-update.netrc` 放在同一分区。 |
| 2 | 镜像内置默认源 | RC43 和上述 RC42 测试 SD 客户端从 GitHub Release 列表按版本号取本板附件。原发行的 RC42 使用本板 Drive 文件夹。 |

内置 GitHub 地址不含版本号。运行 RC 的板能发现后续 RC 和正式版；运行正式版的板只选择正式版。GitHub 草稿不参与比较。板子先验清单签名、板型、版本，发现更高版本才下载同一 Release 的整片镜像。公开仓库可匿名访问。工位需要认证时，可在一张配置盘根目录放置名为 `spios-update.netrc` 的纯文本文件，内容为 `machine api.github.com login YOUR_GITHUB_LOGIN password YOUR_READ_ONLY_TOKEN`。

### 下载清单时报 curl 35

此错误发生在 TLS 握手阶段，此时尚未写入 Flash。在板上首页打开 **Terminal**，先运行 `cat /etc/spios/version /etc/spios/updates/*`，核对正在运行的版本和内置源。GitHub 测试 SD 的两行地址均应包含 `api.github.com/repos/Dangku/spios/releases/`。然后执行以下匿名检查。第二条命令中的 `ai2h` 在 AI2N 上换为 `ai2n`。

```sh
curl -q -sS --max-time 15 -o /dev/null -w 'API HTTP %{http_code}\n' 'https://api.github.com/repos/Dangku/spios/releases?per_page=1'
curl -q -sSL --max-time 20 -o /dev/null -w 'asset %{urle.host} HTTP %{http_code}\n' https://github.com/Dangku/spios/releases/download/v1.0-rc43/spios-update-bpi-ai2h.json
```

正常时两项均返回 HTTP 200。第二项检查公开附件及其跳转；菜单下载附件时使用 GitHub API 的附件 ID。保留报错行、域名和 HTTP 码供定位。HTTP 000 并伴随 curl 35 表示该次握手失败。API 返回 HTTP 403 时，应核对匿名 API 配额或访问限制。[curl 错误码](https://curl.se/libcurl/c/libcurl-errors.html)

## 2. 发布者：上传新版本

两板共用一个 GitHub Release。每板上传 `spios-update-bpi-<板型>.json`、同名 `.minisig` 和清单指定的 `*-factory.img.gz`。从本板工厂 tar 取三个成员，只将清单和签名的附件名加上板名（例如 `spios-update-bpi-ai2h.json`），保留签名内容。附件核验齐全后发布，两板会从同一默认地址发现该版本。

### 维护原 RC42 或配置盘指定的目录

1. 领取新版本的 tar 和 `.sha256`，执行 `sha256sum -c spios-ai2h-v1.0-rc42.tar.sha256`，确认 `OK`。
2. 解开 tar，得到三个文件：

   ```sh
   mkdir -p ~/spios-publish/ai2h
   tar -xf spios-ai2h-v1.0-rc42.tar -C ~/spios-publish/ai2h
   ```

3. 把这三个文件上传到本板的发布目录。每块板一个目录，不能混放：
   - **Google Drive**：上传到旧客户端或配置盘指定的本板 Drive 文件夹。文件夹的常规访问权限保持为「知道链接的任何人 / 查看者」。替换旧版本时，同名的 `spios-update.json` 和 `.minisig` 用 Drive 的「管理版本」上传新版本，同一文件夹中每个文件名只保留一份。旧版本的 `*-factory.img.gz` 可以删除。
   - **FTP 或 HTTPS**：上传到对外服务的板型目录，把目录地址交给操作者写进 `spios-update-<板型>.url`。
4. 用未登录的浏览器打开发布目录，确认能直接看到下面三个文件，并且可以下载：

   ```text
   本板发布目录/
   ├── spios-ai2h-v1.0-rc42-factory.img.gz
   ├── spios-update.json
   └── spios-update.json.minisig
   ```

清单签名使用构建时的更新密钥，板子只接受该密钥签发、板型一致的包。更新途中如果下载或验签失败，Flash 不会被写入，修好发布目录后重试即可。
