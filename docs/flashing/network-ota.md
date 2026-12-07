# 从网络更新 SPIOS

板子已经能进入 SPIOS 并且可以联网时使用。只有服务器上的版本**高于正在运行的 SPIOS**时才会更新。同版重装请用[本地 OTA](local-ota.md)。本地和网络更新都拒绝降级。

## 1. 操作者：在板上更新

1. 在 **Settings** 中接好以太网或连上 WLAN。确认 **Settings → Date & time** 中的时间正确，否则 HTTPS 证书校验会失败。
2. 点 **System info → About SPIOS → Update SPIOS → Network update**。
3. 显示 **SPIOS is up to date**：服务器上没有更高的版本，流程结束。
4. 发现新版时，等板子下载并检查镜像。在 **Update SPIOS firmware?** 页核对板型、目标版本和 `Partitions`。默认构建写入 `user, fip, bl2`，并清除已保存的 U-Boot env。
5. 点 **Write firmware to SPI flash**，保持供电，等出现 **SPIOS update verified**。然后重启，按[冷启动检查](README.md#写入后的冷启动检查)核对版本。

**从 SD 卡启动时要注意：** 界面比较的是 SD 卡上 SPIOS 的版本，不是板载 Flash 里的版本。例如卡和服务器都是 RC42，而 Flash 里还是 RC41，界面也会显示 **SPIOS is up to date**。这种情况请用[本地 OTA](local-ota.md) 把卡上的同版包写进 Flash。

### 板子从哪里下载

| 优先级 | 来源 | 说明 |
| --- | --- | --- |
| 1 | 盘上的 `spios-update-bpi-ai2h.url`（AI2N 为 `spios-update-bpi-ai2n.url`） | 任一已插入的 SD 卡或 U 盘根目录中的纯文本文件，写一行 FTP 或 HTTPS 目录地址，或公开 Drive 文件夹链接。认证 FTP 再在同一盘根目录放 `spios-update.netrc`。所有盘里只能有一份本板的地址文件 |
| 2 | 镜像内置默认源 | 本板的公开 Google Drive 文件夹，构建时写入 `/etc/spios/updates/<板型>` |

两板共用一个 GitHub Release，独立清单和签名的附件名含板型。现有 RC42 固定请求原名清单，发布者请把本板工厂 tar 解出的三个原名文件放到该板的更新目录。新版客户端支持按板名取清单、仓库允许匿名下载后，才可直连统一 Release。[本版 OTA 附件](https://github.com/Dangku/spios/releases/tag/v1.0-rc42)

使用内置默认源时不需要插配置盘。2026-12-05 之前构建的 SPIOS 没有内置 OTA 地址，必须用配置盘指定。两处都没有地址时，界面提示 `no SPIOS update server configured`。

## 2. 发布者：上传新版本

1. 领取新版本的 tar 和 `.sha256`，执行 `sha256sum -c spios-ai2h-v1.0-rc42.tar.sha256`，确认 `OK`。
2. 解开 tar，得到三个文件：

   ```sh
   mkdir -p ~/spios-publish/ai2h
   tar -xf spios-ai2h-v1.0-rc42.tar -C ~/spios-publish/ai2h
   ```

3. 把这三个文件上传到本板的发布目录。每块板一个目录，不能混放：
   - **Google Drive（内置默认源）**：上传到上表中本板的 Drive 文件夹。文件夹的常规访问权限保持为「知道链接的任何人 / 查看者」。替换旧版本时，同名的 `spios-update.json` 和 `.minisig` 用 Drive 的「管理版本」上传新版本，同一文件夹中每个文件名只保留一份。旧版本的 `*-factory.img.gz` 可以删除。
   - **FTP 或 HTTPS**：上传到对外服务的板型目录，把目录地址交给操作者写进 `spios-update-<板型>.url`。
4. 用未登录的浏览器打开发布目录，确认能直接看到下面三个文件，并且可以下载：

   ```text
   本板发布目录/
   ├── spios-ai2h-v1.0-rc42-factory.img.gz
   ├── spios-update.json
   └── spios-update.json.minisig
   ```

清单签名使用构建时的更新密钥，板子只接受该密钥签发、板型一致的包。更新途中如果下载或验签失败，Flash 不会被写入，修好发布目录后重试即可。
