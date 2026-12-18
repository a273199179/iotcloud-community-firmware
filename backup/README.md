# 斐讯 M1 巴法云固件改造 — 成果备份（换机恢复包）

本目录包含斐讯悟空 M1 空气质量检测器改造为直连巴法云（sensor004 主题）的**全部成果**。
换机后按本说明即可完整恢复，无需依赖旧电脑。

> 安全说明：本备份包**不含任何密钥或令牌**。巴法云 appID/secretKey、GitHub 令牌均未写入这里。
> 换机后如需重新配置或重新编译，请重新提供/生成，按本文对应步骤填入。

---

## 一、当前成果状态（截至 2026-12-16）

- 设备地址：`http://192.168.1.144/`（局域网），无 Web 密码。
- 设备已刷入最终改造固件，版本 `1.1.1-beta.5-2f7bad`。
- 传感器四项数据有效：温度 / 湿度 / PM2.5 / 甲醛。
- MQTT 状态 `ready`、`connected=true`，错误数 0、重连数 0。
- 巴法云主题 `sensor004` 每约 5 秒收到一条：
  `on#温度#湿度#PM2.5#甲醛`（例：`on#21.2#39.3#12#0.070`）。
- 固件 SHA256：`16d240015685cd8b8e522ed6329279026df60e601eb4902cfa1ac57b0270a549`
  （见 `firmware/SHA256SUMS-m1`，刷入前务必复核）。

---

## 二、目录内容

```
m1_bemfa_backup/
├─ firmware/
│   ├─ phicomm_m1.ota.bin.raw         最终巴法云固件（已刷入设备，740380B，未签名 OTA 用）
│   ├─ phicomm_m1.all.bin             完整镜像（仅救砖/有线刷机用，勿当 OTA 上传）
│   ├─ SHA256SUMS-m1                  上述两份固件的 SHA256 校验
│   ├─ phicomm_m1.ota.bin.signed.stock  官方原版签名固件（救砖/回退用）
│   └─ SHA256SUMS-stock-m1            官方原版校验
├─ source/
│   ├─ M1_mqtt.c                      最终 M1/mqtt.c（= 仓库 feature/bemfa 分支同名文件）
│   ├─ common_mqtt_session.c          最终 common/mqtt/session.c（同上）
│   └─ bemfa.patch                    最初的旁路增量补丁（历史参考）
├─ scripts/
│   ├─ gh_build.py                    GitHub API 编译自动化（check/fork/branch/push/status/artifacts）
│   ├─ download_artifact.py           下载 Actions 产物固件
│   ├─ verify_ota.py                  本地复刻设备端 11 项 OTA 校验（刷机前必跑）
│   └─ monitor.py                     监控编译任务状态
└─ README.md                          本说明
```

---

## 三、换机后如何恢复

成果同时保存在两个远端，任选其一取回：

1. **GitHub 远端仓库**：`a273199179/iotcloud-community-firmware`，分支 `feature/bemfa`
   （源码 `M1/mqtt.c`、`common/mqtt/session.c` 为最终生效版；本备份包的固件与脚本在 `backup/` 目录）。
   - 换机后：`git clone -b feature/bemfa https://github.com/a273199179/iotcloud-community-firmware.git`
2. **WorkBuddy 资料库云端**：本目录打包的 zip 与最终固件，登录后即可下载。

---

## 四、常见操作

### 4.1 重新刷入固件（设备已刷好则无需做）

```bash
SIZE=$(stat -c %s firmware/phicomm_m1.ota.bin.raw)
curl -s -X POST -H "Content-Type: application/octet-stream" -H "Content-Length: $SIZE" \
  --data-binary @firmware/phicomm_m1.ota.bin.raw \
  http://192.168.1.144/api/v1/ota/upload-unsigned
```

刷入前先校验固件未被破坏：

```bash
python3 scripts/verify_ota.py firmware/phicomm_m1.ota.bin.raw   # 应显示 ALL_PASS
sha256sum -c firmware/SHA256SUMS-m1
```

设备返回 `OTA verified; rebooting` 后约 20~30 秒重启上线，
用 `curl http://192.168.1.144/api/v1/info` 确认版本。

### 4.2 配置巴法云（换机不影响已配置好的设备；仅重刷后需要）

设备 API 用 msgpack 编码，POST `/api/v1/command`：

```
action = "config.set"
params = {
  "section": "mqtt",
  "values": {
    "host": "bemfa.com",
    "port": 9501,
    "user": "<你的 appID>",
    "password": "<你的 secretKey>"
  }
}
```

鉴权走巴法云方式二：clientId 用固件生成的 `m1_<mac>` 即可，靠 username=appID / password=secretKey 通过。
密钥请从巴法云控制台重新获取，不要写进任何文件。配置后重启设备使其生效。

### 4.3 修改源码并重新编译（一般不需要）

改动点在 `source/M1_mqtt.c` 与 `source/common_mqtt_session.c`，核心是：
- 主机含 `bemfa` 时，`bemfa_uplink()` 用 QoS0 上报 `sensor004`；
- 跳过固件默认的所有 QoS1 发布（巴法云不回 PUBACK，会导致无限重连）；
- 巴法云模式下不做 HA 发现包 / availability / ACL 订阅。

重新编译流程：
1. 生成 GitHub classic PAT（勾 `repo` 权限），写入 `scripts/gh_token.txt`（同目录）。
2. `python3 scripts/gh_build.py check` 确认账号。
3. 用 `put_file` 把两份源码推到 `feature/bemfa` 分支对应路径，触发仓库自带 `build.yml`。
4. `python3 scripts/download_artifact.py <RUN_ID>` 下载产物。
5. 按 4.1 校验并刷入。

编译关键点：分支必须重置到 commit `84c065`（与设备同源），否则 `connection_services_mico.h` 缺失导致编译失败。

---

## 五、安全与红线

- 设备是唯一一台、无 TTL 救砖条件，改造全程采用**旁路增量**：原逻辑零改动，即使巴法云不通，设备照常开机工作。
- 每次刷入前都用 `verify_ota.py` 复刻设备端 11 项校验（长度/payload/magic/ABI/产品串/CRC16/内核 MD5/尾部 MD5），全过才刷。
- 救砖：用 `firmware/phicomm_m1.all.bin` 走有线/官方途径恢复；`phicomm_m1.ota.bin.signed.stock` 为官方原版，可 OTA 回退。
- 密钥与令牌不要写入本备份包或提交到仓库。
