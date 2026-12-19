# 准备写入程序

仅 `create`、`edit` 和修改预演需要第三方 [xmind-cli-lite](https://github.com/dfxyz/xmind-cli-lite/tree/f89d685d20250c143c022b89711305b14ad27eda)。技能包不附带二进制文件，不会自动下载或安装依赖。首次获取源码和构建依赖需联网或已有离线缓存。执行前确认用户允许在目标目录准备这些依赖。

## 已有可信构建

由使用者设置以下两个环境变量。脚本每次调用前按文件内容核对 SHA-256，不从导图、输入 JSON 或当前目录猜测程序位置。哈希用于核对所选构建，不能证明来源可靠。

```powershell
$env:XMIND_LITE_EXE = "D:\tools\xmind-cli-lite.exe"
$env:XMIND_LITE_SHA256 = "<已核实的这份构建的 SHA-256>"
```

## 从固定源码自行构建

需要 Git、支持 Rust 2024 的稳定版工具链和对应平台的链接器。以下示例在新的本地目录构建，不需要全局安装该 CLI。请先检查来源和代码，再执行构建。出现错误就停止。

```powershell
$rev = "f89d685d20250c143c022b89711305b14ad27eda"
git clone --no-checkout https://github.com/dfxyz/xmind-cli-lite.git xmind-cli-lite
if ($LASTEXITCODE) { throw "clone failed" }
git -C xmind-cli-lite checkout --detach $rev
if ($LASTEXITCODE -or (git -C xmind-cli-lite rev-parse HEAD) -ne $rev) { throw "revision mismatch" }
cargo build --release --locked --manifest-path xmind-cli-lite/Cargo.toml
if ($LASTEXITCODE) { throw "build failed" }
$env:XMIND_LITE_EXE = (Resolve-Path -LiteralPath "xmind-cli-lite/target/release/xmind-cli-lite.exe" -ErrorAction Stop).Path
$env:XMIND_LITE_SHA256 = (Get-FileHash -LiteralPath $env:XMIND_LITE_EXE -Algorithm SHA256).Hash
```

在完成可信构建时记录一次路径和哈希。换终端后使用已记录值，遇到不匹配时检查来源和版本，勿直接刷新哈希。不同构建可能产生不同的哈希。

在技能仓库根目录运行 `python -B -m unittest discover -s tests/xmind-native -v`。未设置两个变量时跳过需要写入程序的三项集成测试。只配置了一项或哈希不匹配时，写入测试应失败。
