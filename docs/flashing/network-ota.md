# 从网络更新 SPIOS

板子已经能进入 SPIOS 并且可以联网时使用。只有服务器上的版本**高于正在运行的 SPIOS**时才会更新。同版重装请用[本地 OTA](local-ota.md)。本地和网络更新都拒绝降级。

## 1. 操作者：在板上更新

1. 在 **Settings** 中接好以太网或连上 WLAN。确认 **Settings → Date & time** 中的时间正确，否则 HTTPS 证书校验会失败。
2. 点 **System info → About SPIOS → Update SPIOS → Network update**。
3. 显示 **SPIOS is up to date**：服务器上没有更高的版本，流程结束。
4. 发现新版时，等板子下载并检查镜像。在 **Update SPIOS firmware?** 页核对板型、目标版本和 `Partitions`。默认构建写入 `user, fip, bl2`，并清除已保存的 U-Boot env。
5. 点 **Write firmware to SPI flash**，保持供电，等出现 **SPIOS update verified**。然后重启，按[冷启动检查](README.md#写入后的冷启动检查)核对版本。

**从 SD 卡启动时要注意：** 界面比较的是 SD 卡上 SPIOS 的版本，不是板载 Flash 里的版本。例如卡和服务器都是 RC42，而 Flash 里还是 RC41，界面也会显示 **SPIOS is up to date**。这种情况请用[本地 OTA](local-ota.md) 把卡上的同版包写进 Flash。

### 用 RC43 测试 SD 卡验证升级到 RC44

1. 在 [RC44 Release](https://github.com/Dangku/spios/releases/tag/v1.0-rc44) 下载本板的 `spios-<板型>-v1.0-rc43-github-ota-test-sdboot.tar.gz` 和 `SHA256SUMS`，在下载目录运行 `sha256sum -c --ignore-missing SHA256SUMS`。解包到空目录，进入该目录运行 `sha256sum -c SHA256SUMS`。请使用 RC44 Release 中的这个测试包；RC43 Release 中的 SD 包仍通过 GitHub API 检查更新。
2. 取第一分区为 FAT32 的空白测试卡。板载 U-Boot 能从 SD 启动时，将包内的 `boot.scr`、`.itb` 按原名复制到分区根目录。只写了 spiloader 的板还要[写入 SD 启动区](sd-boot-flash.md#2-空板工位卡分区并写启动区)。插卡启动，在 **About SPIOS** 确认版本为 RC43。
3. 拔掉含有 `spios-update-<板型>.url` 的配置盘，使用内置地址。保留正在启动的测试 SD 卡。
4. 按上节进入 **Network update**，应看到 **v1.0-rc43 to v1.0-rc44**。核对板型后确认写入，等 **SPIOS update verified**。关机拔掉测试卡，按冷启动步骤进入板载 RC44，核对版本。再次检查更新，应显示 **SPIOS is up to date**。

### 板子从哪里下载

| 优先级 | 来源 | 说明 |
| --- | --- | --- |
| 1 | 盘上的 `spios-update-bpi-ai2h.url` 或 `spios-update-bpi-ai2n.url` | 一行 FTP、HTTPS 目录或公开 Drive 文件夹地址。同板只放一份；如需认证，将 `spios-update.netrc` 放在同一分区。 |
| 2 | 镜像内置默认源 | `https://github.com/Dangku/spios/releases/latest/download/`，由 GitHub 跳转到标为 Latest 的 Release。 |

使用内置地址时，板子先下载本板的清单和签名，验过签名、板型和版本，发现更高版本后再从该版本的 Release 下载整片镜像。全程匿名访问，不调用 GitHub API，也不需要 Token。板子须能访问 `github.com` 和 `release-assets.githubusercontent.com`。

### 下载清单失败

此时尚未写入 Flash。在板上首页打开 **Terminal**，先运行 `cat /etc/spios/version /etc/spios/updates/*` 核对版本和内置地址，再执行下面的命令。AI2N 将 `ai2h` 换为 `ai2n`。

```sh
curl -q -sSL --max-time 20 -o /dev/null -w '%{urle.host} HTTP %{http_code}\n' https://github.com/Dangku/spios/releases/latest/download/spios-update-bpi-ai2h.json
```

| 结果 | 检查 |
| --- | --- |
| `release-assets.githubusercontent.com HTTP 200` | 下载正常，返回菜单重试 |
| HTTP 404 | 仓库没有标为 Latest 的正式 Release，或该 Release 缺少本板清单 |
| HTTP 000 和 curl 35 | TLS 握手失败。核对板上时间，以及当前网络到报错域名的连接 |

## 2. 发布者：上传新版本

两板共用一个 GitHub Release。每板上传 `spios-update-bpi-<板型>.json`、同名 `.minisig` 和清单指定的 `*-factory.img.gz`。从本板工厂 tar 取三个成员，只将清单和签名的附件名加上板名，保留签名内容。Release 标签须与清单中的版本一致。

先以草稿上传，附件核验齐全后再发布，**取消 Pre-release，并设为 Latest**。板子只会发现标为 Latest 的版本。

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
