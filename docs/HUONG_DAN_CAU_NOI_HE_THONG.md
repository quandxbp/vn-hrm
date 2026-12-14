# Hướng dẫn tạo, vận hành và di chuyển cầu nối Công dân số

Cập nhật **06/11/2026**. Quy trình phát hành hiện hành ở mục “Triển khai mã nguồn từ Git” cuối tài liệu. Tài liệu bàn giao cho người quản trị và AI tiếp nhận. Cấu hình và kết quả dưới đây phản ánh lần triển khai này; phải kiểm tra trạng thái thực tế trước khi thay đổi. Tài liệu không chứa private key, mật khẩu hoặc khóa truy cập.

## 1. Mục tiêu và mô hình đang chạy

Odoo 17 và PostgreSQL chạy trên VPS .103. Máy .105 làm cầu nối Internet. Vercel cung cấp URL công khai và chuyển yêu cầu về cầu nối, không chạy Odoo hoặc database.

~~~text
Người dùng Internet
  → https://congdanso-binhphuoc.vercel.app
  → Vercel external rewrite, set request header x-cds-origin-key
  → https://buddy-surprising-fans-americas.trycloudflare.com
  → cloudflared trên 192.168.110.105
  → Node proxy 127.0.0.1:18105 trên .105
  → http://10.77.160.103:8079
  → Odoo 17 → PostgreSQL
~~~

Chặng Internet dùng HTTPS/tunnel mã hóa. Chặng proxy .105 → Odoo .103 hiện dùng HTTP trong mạng riêng, giới hạn IP nguồn bằng firewall; không phải TLS đầu cuối tới Odoo.

| Thành phần | Giá trị tại thời điểm bàn giao |
| --- | --- |
| Project nguồn | D:\Software\congdanso |
| VPS ứng dụng | 10.77.160.103, Windows Server 2019 |
| Thư mục ứng dụng | C:\congdanso trên .103 |
| Compose thực tế trên VPS | C:\congdanso\compose.yml; project congdanso |
| Cổng Odoo / database | 8079 / congdanso |
| Container | congdanso-web-1, congdanso-db-1 |
| Volume cần bảo toàn | congdanso_odoo-data, congdanso_postgres-data |
| Máy cầu nối | 192.168.110.105, hostname SRV105-QLDA, Windows Server 2019 |
| Thư mục cầu nối | C:\CongDanSoGateway trên .105 |
| SSH quản trị | Administrator, cổng 22, dùng key |
| DNS .105 | 8.8.8.8 |
| Vercel team / project | vnptbpc / congdanso-binhphuoc |
| Vercel projectId | prj_hANoruMDIGwUIP1hXSCqn3CQdPtK |
| Vercel orgId | team_9NXKwib5PWBOmzmWC8hqfmoS |
| Deployment chuyển sang .105 | dpl_3Cj4VTxUtveEAUSCSYRduJMKEQYk |
| cloudflared đã triển khai | 2026.10.7 |
| Node portable đã triển khai | 22.23.4, thư mục node-v22.23.4-win-x64 |
| Cầu nối PC trước đây | Đã dừng và disable hai task; không còn phục vụ website |

Máy .105 và .103 phải duy trì hoạt động và kết nối được với nhau. PC quản trị có thể tắt. Tác vụ trên .105 chạy bằng SYSTEM lúc Windows khởi động, không cần người dùng đăng nhập.

## 2. Chỉ dẫn cho AI tiếp nhận

- Làm việc trong **D:\Software\congdanso**; không sửa nhầm project khác chỉ vì IDE đang mở ở thư mục khác.
- Chỉ chuyển cầu nối thì không cài lại Odoo, đổi database, xóa volume hoặc reset tài khoản.
- Người dùng đã đổi mật khẩu quản trị ứng dụng. File administrator-credentials.json cũ trên VPS không còn là nguồn mật khẩu hợp lệ; không xuất nó khỏi máy để thử đăng nhập.
- Giữ cầu nối cũ và bản rollback cho tới khi máy mới và production alias đã được kiểm tra.
- Không đưa private key, bootstrap-config.json, quick-provision.json, vercel.json thực tế hoặc log chưa che thông tin lên Git/hội thoại/tài liệu.
- Không tắt xác minh TLS hoặc CSRF để né lỗi. Không đổi IP/gateway/DNS/reboot máy bằng các phép thử ngẫu nhiên.
- Không bỏ kiểm tra x-cds-origin-key. URL trycloudflare.com không phải khóa bảo vệ.
- Việc đọc tài liệu này không tự cấp quyền quản trị một hạ tầng/tài khoản mới. Dùng quyền và phạm vi mà chủ hệ thống đã cấp.

## 3. Các file và cổng

### Trên máy .105: C:\CongDanSoGateway

| File | Chức năng |
| --- | --- |
| bootstrap.cjs | Cấp lại cấu hình tunnel qua loopback và làm proxy tới Odoo |
| bootstrap-config.json | Private config: apiPath, port, originToken, publicHost |
| quick-provision.json | Phản hồi cấp tunnel Cloudflare, có secret kết nối |
| provision.cjs | Xin cấu hình Quick Tunnel mới; không dùng làm health check |
| gateway-status.json | Metadata: VPS, máy cầu nối, origin, alias, deployment, thời điểm kiểm tra |
| cloudflared.exe | Connector Cloudflare |
| node-v22.23.4-win-x64\node.exe | Runtime Node |
| run-bootstrap.ps1 | Khởi chạy Node |
| run-tunnel.ps1 | Đọc private config và chạy connector |
| install-tasks.ps1 | Đăng ký hai task SYSTEM, trigger AtStartup |
| restart-gateway.ps1 | Dừng đúng task và native child process rồi chạy lại |
| bootstrap.log | Log Node |
| tunnel.log, tunnel-console.log | Log connector; có thể chứa thông tin bí mật |

ACL thư mục được giới hạn cho SYSTEM và Administrators. Sao lưu private config qua kênh bảo vệ, không copy nguyên thư mục vào repository.

| Địa chỉ | Vai trò |
| --- | --- |
| 127.0.0.1:18104 | API cấp lại cache quick-provision.json |
| 127.0.0.1:18105 | Proxy HTTP có kiểm tra khóa |
| 127.0.0.1:18106/ready | Health endpoint cloudflared |
| Cloudflare edge:7844 | Outbound QUIC/UDP hoặc HTTP2/TCP |
| api.trycloudflare.com:443 | Xin tunnel mới bằng HTTPS |

Các cổng 18104–18106 chỉ bind loopback, không mở cho LAN/Internet.

Hai Scheduled Task: **CongDanSoGatewayBootstrap**, **CongDanSoGatewayTunnel**. Cả hai chạy SYSTEM, AtStartup, không giới hạn thời gian, restart khi lỗi sau 1 phút, tối đa 999 lần, MultipleInstances=IgnoreNew. Đây là Scheduled Task, không phải Windows Service được tạo bằng cloudflared service install.

### File nguồn trong repository

- deploy/gateway/bootstrap.cjs
- deploy/gateway/restart-gateway.ps1
- deploy/gateway/.gitignore
- deploy/vercel/vercel.template.json
- deploy/vercel/configure-origin.ps1
- deploy/vercel/public/index.html

**Chỗ đang cố định:** bootstrap.cjs hardcode upstream 10.77.160.103:8079 và proxy port 18105. restart-gateway.ps1 kiểm tra metadata.vps phải là 10.77.160.103. Nếu đổi hệ thống đích, sửa các điểm này; chỉ đổi metadata là chưa đủ.

**Helper Vercel:** configure-origin.ps1 hiện chỉ chấp nhận khóa hex 64 ký tự; .105 đang dùng Base64 của 32 byte ngẫu nhiên. Proxy chấp nhận cả hai dạng. Helper sẽ từ chối khóa hiện tại; dùng cách sinh cấu hình từ template ở mục 7 hoặc cập nhật validator có kiểm tra. Không tự xoay khóa đang chạy chỉ để vượt validator.

## 4. Kiểm tra máy ứng viên trước khi dựng

Chạy PowerShell Administrator trên máy dự kiến làm cầu nối:

~~~powershell
hostname
Get-NetIPAddress -AddressFamily IPv4
Get-DnsClientServerAddress -AddressFamily IPv4
Test-NetConnection 10.77.160.103 -Port 8079
Invoke-WebRequest http://10.77.160.103:8079/khao-sat -UseBasicParsing -TimeoutSec 10
Resolve-DnsName _v2-origintunneld._tcp.argotunnel.com -Type SRV
Resolve-DnsName region1.v2.argotunnel.com
Resolve-DnsName region2.v2.argotunnel.com
~~~

Cần đạt cả ba lớp: gọi Odoo 200; connector đăng ký tunnel thật và /ready=200; truy cập thử thành công từ bên ngoài. Nếu chỉ thử kết nối, dùng Hello World hoặc trang không có dữ liệu công dân trước.

Theo [yêu cầu mạng Cloudflare](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/configure-tunnels/tunnel-with-firewall/), connector cần outbound 7844/UDP cho QUIC hoặc 7844/TCP cho HTTP2. Nếu mạng lọc SNI, đối chiếu hostname trong tài liệu chính thức. TCP connect thành công không chứng minh TLS hoặc đăng ký tunnel thành công.

GET https://api.trycloudflare.com trả HTTP 405 có thể chứng minh đã tới API qua HTTPS; chưa chứng minh POST cấp tunnel hoặc kết nối edge hoạt động. Trình duyệt RDP truy cập được cũng chưa chứng minh tiến trình chạy SYSTEM truy cập được.

### Rule firewall trên VPS .103

Đã có rule **CongDanSo-Gateway105-Odoo8079**, cho phép TCP 8079 từ riêng 192.168.110.105. Giữ nguyên rule cũ của PC/mạng nội bộ.

~~~powershell
# Chạy trên .103, chỉ đọc.
Get-NetFirewallRule -Name CongDanSo-Gateway105-Odoo8079 | Get-NetFirewallAddressFilter
~~~

Khi đổi máy, tạo rule riêng bằng IP nguồn mới sau khi kiểm tra địa chỉ .103 thực tế nhìn thấy:

~~~powershell
# Chạy trên .103; thay placeholder trước khi chạy.
New-NetFirewallRule -Name CongDanSo-GatewayNEW-Odoo8079 -DisplayName 'Cong Dan So gateway NEW to Odoo' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8079 -RemoteAddress 'IP_MAY_CAU_NOI_MOI' -Profile Any
~~~

Không mở RemoteAddress Any để né lỗi. Lần đầu .105 vào được SSH/RDP của .103 nhưng cổng 8079 timeout; bổ sung đúng rule IP đã giải quyết được.

## 5. SSH và xác minh danh tính

Dùng private key của quản trị hoặc key riêng được cấp. Không có private key trong tài liệu/repository. Với máy mới, đối chiếu fingerprint qua kênh tin cậy rồi mới lưu known_hosts; không dùng StrictHostKeyChecking=no.

Fingerprint đã được dùng:

~~~text
.103: SHA256:cp2o3MbZU+1FFTf68A4jghfAjcHtG01sft+eTe9/Gyc
.105: SHA256:cp2o3MbZU+1FFTf68A4jghfAjcHtG01sft+eTe9/Gyc
~~~

Hai máy đang có cùng host key; không suy ra chúng là cùng máy. Đã xác minh .105 có hostname SRV105-QLDA và IP 192.168.110.105. Không sao chép host key này sang máy mới như một bước dựng hệ thống.

Client SSH từng cần các tùy chọn tương thích sau:

~~~text
BatchMode yes
StrictHostKeyChecking yes
ConnectTimeout 15
ServerAliveInterval 15
ServerAliveCountMax 3
IPQoS none
KexAlgorithms curve25519-sha256
~~~

Các file SSH và profile Vercel trong TEMP trên PC từ phiên trước có thể bị dọn. Không coi đường dẫn tạm là điều kiện lâu dài. Nếu hết phiên Vercel, đăng nhập lại qua trình duyệt/device flow; không yêu cầu mật khẩu/token gửi vào chat.

## 6. Dựng cầu nối mới

### 6.1. Chuẩn bị

Tạo thư mục riêng và ACL trước khi ghi secret:

~~~powershell
$root='C:\CongDanSoGateway'
New-Item -ItemType Directory -Path $root -Force | Out-Null
icacls $root /inheritance:r /grant:r '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F'
~~~

Tải Windows x64 từ [cloudflared releases](https://github.com/cloudflare/cloudflared/releases) và [Node](https://nodejs.org/en/download); kiểm tra checksum của đúng bản. Dùng đường dẫn tuyệt đối vì SYSTEM có PATH/profile khác Administrator.

SHA-256 của file đã dùng, không áp dụng cho phiên bản khác:

~~~text
cloudflared 2026.10.7 windows-amd64.exe:
2493dbc168923bb3e59e5e7716f71deced92992eea9acd6e9d74f84ac7751343
node-v22.23.4-win-x64.zip:
cbc74b5e0982c9dbb41525fd8fb5dcd32fbee237863f7829072f4639a1ce5f20
~~~

Copy bootstrap.cjs từ repository. Rà soát upstream/cổng/host khi áp dụng cho hệ thống khác.

### 6.2. Tạo private config mới

Ví dụ tạo khóa hex để dùng được với cả proxy và helper Vercel. Không ghi đè config đang phục vụ.

~~~powershell
$root='C:\CongDanSoGateway'
if(Test-Path ($root+'\bootstrap-config.json')){throw 'Config exists; do not overwrite'}
$bytes=New-Object byte[] 32
$rng=[Security.Cryptography.RandomNumberGenerator]::Create()
try{$rng.GetBytes($bytes)}finally{$rng.Dispose()}
$token=([BitConverter]::ToString($bytes)).Replace('-','').ToLowerInvariant()
$cfg=@{apiPath=('/'+[guid]::NewGuid().ToString('N')+'/tunnel');port=18104;originToken=$token;publicHost='congdanso-binhphuoc.vercel.app'}
[IO.File]::WriteAllText(($root+'\bootstrap-config.json'),($cfg|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
~~~

apiPath bảo vệ API bootstrap loopback. originToken xác thực Vercel với proxy. secret trong quick-provision.json xác thực connector với Cloudflare. Đây là ba giá trị có vai trò khác nhau.

### 6.3. Xin Quick Tunnel và lưu cache

Cách đang dùng: Node POST tới https://api.trycloudflare.com/tunnel, lưu nguyên JSON phản hồi vào quick-provision.json. bootstrap.cjs phục vụ lại JSON qua loopback cho cloudflared. Nhờ cache, lần restart đã kiểm tra giữ được cùng origin.

Có thể lấy provision.cjs từ máy đang chạy để tham khảo. Nếu phải viết lại, lưu JavaScript dưới đây thành provision.cjs cạnh bootstrap.cjs:

~~~javascript
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  const file = path.join(__dirname, 'quick-provision.json');
  if (fs.existsSync(file)) throw Error('Provision exists; back up before replacing');
  const response = await fetch('https://api.trycloudflare.com/tunnel', {
    method: 'POST', signal: AbortSignal.timeout(20000)
  });
  if (!response.ok) throw Error('Provision HTTP ' + response.status);
  const data = await response.json();
  if (!data.success || !data.result?.secret ||
      !/^[a-z0-9-]+\.trycloudflare\.com$/.test(data.result.hostname)) {
    throw Error('Invalid provisioning response');
  }
  fs.writeFileSync(file, JSON.stringify(data));
  console.log('PUBLIC_ORIGIN=https://' + data.result.hostname);
})().catch(error => { console.error(error.message); process.exit(1); });
~~~

~~~powershell
& C:\CongDanSoGateway\node-v22.23.4-win-x64\node.exe C:\CongDanSoGateway\provision.cjs
~~~

**Không chạy lại provision.cjs trên máy đang phục vụ như một health check.** Script thực tế đã triển khai không có guard chống ghi đè như ví dụ trên; chạy lại có thể thay origin và làm Vercel lệch cấu hình.

Cách cache dùng tùy chọn --quick-service và cấu trúc phản hồi của bản 2026.10.7. Đây không phải cam kết API lưu tunnel dài hạn. Khi nâng phiên bản, kiểm tra lại [mã nguồn Cloudflare](https://github.com/cloudflare/cloudflared/blob/2026.10.7/cmd/cloudflared/tunnel/quick_tunnel.go).

### 6.4. Script chạy Node và connector

Có thể copy các script không chứa secret từ máy .105 rồi rà soát đường dẫn. Nội dung tương đương:

**run-bootstrap.ps1**

~~~powershell
$ErrorActionPreference='Stop'
$root='C:\CongDanSoGateway'
& ($root+'\node-v22.23.4-win-x64\node.exe') ($root+'\bootstrap.cjs') *>> ($root+'\bootstrap.log')
exit $LASTEXITCODE
~~~

**run-tunnel.ps1**

~~~powershell
$ErrorActionPreference='Stop'
$root='C:\CongDanSoGateway'
$config=Get-Content ($root+'\bootstrap-config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$api='http://127.0.0.1:18104'+($config.apiPath -replace '/tunnel$','')
$ErrorActionPreference='Continue'
& ($root+'\cloudflared.exe') tunnel --no-autoupdate --protocol auto --edge-ip-version 4 --quick-service $api --url http://127.0.0.1:18105 --http-host-header congdanso-binhphuoc.vercel.app --metrics 127.0.0.1:18106 --logfile ($root+'\tunnel.log') *>> ($root+'\tunnel-console.log')
exit $LASTEXITCODE
~~~

Điểm dễ sai:

- Connector tự nối /tunnel vào quick-service. apiPath trong config có /tunnel; script bỏ hậu tố trước khi truyền quick-service. Sai đường dẫn sẽ nhận 404 từ API nội bộ.
- PowerShell 5.1 có thể dừng script khi native program ghi log ra stderr nếu ErrorActionPreference=Stop. Bản đang chạy chuyển Continue ngay trước cloudflared; lỗi đọc config vẫn được bắt trước đó.
- Script PowerShell có tiếng Việt nên lưu UTF-8 có BOM để PowerShell 5.1 đọc đúng; JSON/JavaScript dùng UTF-8, ưu tiên không BOM.
- Không in nguyên log connector: dòng Settings có thể chứa đường dẫn bootstrap bí mật.

### 6.5. Đăng ký Scheduled Task SYSTEM

Dùng file install-tasks.ps1 trên .105 hoặc đoạn tương đương dưới đây. Kiểm tra task trùng tên trước khi dùng Force trên máy mới.

~~~powershell
$root='C:\CongDanSoGateway'
$principal=New-ScheduledTaskPrincipal -UserId SYSTEM -LogonType ServiceAccount -RunLevel Highest
$trigger=New-ScheduledTaskTrigger -AtStartup
$settings=New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$items=@(@{Name='CongDanSoGatewayBootstrap';Script='run-bootstrap.ps1'},@{Name='CongDanSoGatewayTunnel';Script='run-tunnel.ps1'})
foreach($item in $items){
    $action=New-ScheduledTaskAction -Execute 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -Argument ('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File '+$root+'\'+$item.Script) -WorkingDirectory $root
    Register-ScheduledTask -TaskName $item.Name -Action $action -Principal $principal -Trigger $trigger -Settings $settings -Force | Out-Null
}
Start-ScheduledTask CongDanSoGatewayBootstrap
Start-Sleep -Seconds 2
Start-ScheduledTask CongDanSoGatewayTunnel
~~~

Tạo gateway-status.json với ít nhất vps, gatewayHost, gatewayHostname, origin, alias, gatewayMode, lastVerifiedUtc. Thêm deploymentId sau khi Vercel deploy thành công. Không ghi secret vào metadata. Copy restart-gateway.ps1 từ repository sang thư mục cầu nối.

Mẫu metadata mới, phải thay placeholder:

~~~json
{
  "vps": "10.77.160.103",
  "gatewayHost": "IP_MAY_CAU_NOI",
  "gatewayHostname": "TEN_MAY",
  "origin": "https://HOSTNAME.trycloudflare.com",
  "alias": "https://congdanso-binhphuoc.vercel.app",
  "gatewayMode": "dedicated-windows-relay",
  "lastVerifiedUtc": "THOI_DIEM_UTC"
}
~~~

## 7. Vercel và bảo vệ HTTP proxy

### Nguyên tắc

Vercel phải **set/ghi đè request header** x-cds-origin-key bằng đúng originToken; không nhầm với response header. Proxy kiểm tra khóa trước khi chuyển yêu cầu tới Odoo.

Proxy còn chuẩn hóa Host/X-Forwarded-Host, X-Forwarded-Proto=https và IP người dùng; bỏ header nội bộ trước Odoo; giữ cookie, thêm Secure; đặt Cache-Control private, no-store. Giữ hành vi này khi tái sử dụng.

Odoo .103 đã có proxy_mode=True, list_db=False, dbfilter cho congdanso, web.base.url là URL Vercel và web.base.url.freeze=True. Chỉ đổi máy cầu nối thì giữ nguyên. Đổi tên miền phải cập nhật publicHost, script connector và URL Odoo tương ứng.

### Sinh cấu hình từ template

Dùng thư mục deploy riêng có ACL bảo vệ. Gói upload chỉ cần public/index.html, vercel.json và file bỏ qua; không đặt provision/config bí mật của connector vào thư mục upload.

Ví dụ giả định máy thao tác có quyền đọc private config và có repository. Nếu triển khai từ PC quản trị, chuyển file cần thiết qua SSH vào thư mục riêng trước; không in khóa.

~~~powershell
$repo='D:\Software\congdanso'
$gateway='C:\CongDanSoGateway'
$output='C:\CongDanSoGateway\vercel-deploy'
$origin='https://HOSTNAME_MOI.trycloudflare.com'
New-Item -ItemType Directory -Path ($output+'\public') -Force | Out-Null
$cfg=Get-Content ($gateway+'\bootstrap-config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$template=Get-Content ($repo+'\deploy\vercel\vercel.template.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$template.routes[0].dest=$origin+'/$1'
$template.routes[0].transforms[0].args=$cfg.originToken
[IO.File]::WriteAllText(($output+'\vercel.json'),($template|ConvertTo-Json -Depth 15),[Text.UTF8Encoding]::new($false))
Copy-Item ($repo+'\deploy\vercel\public\index.html') ($output+'\public\index.html')
Set-Content ($output+'\.vercelignore') @('.env*','.vercel/','.git/') -Encoding ASCII
~~~

Template dùng routes external rewrite và request.headers transform. Không tự thay bằng serverless Function proxy nếu chưa đánh giá giới hạn request/body và cookie. Không bật cache cho form hoặc phiên đăng nhập.

### Liên kết đúng project và deploy

Máy triển khai cần Node/npm và Vercel CLI; bản đã dùng là 65.10.0. Đăng nhập tài khoản chủ hệ thống, liên kết project có sẵn:

~~~powershell
vercel login
vercel link --scope vnptbpc --project congdanso-binhphuoc --cwd 'DUONG_DAN_DEPLOY'
vercel deploy --prod --yes --cwd 'DUONG_DAN_DEPLOY'
~~~

Nếu dùng profile CLI riêng, thêm đúng --global-config vào lệnh. Đối chiếu .vercel/project.json với projectId/orgId mục 1 trước khi deploy; không tạo nhầm project mới.

Gói deploy lần chuyển này trên PC: C:\Users\Admin\AppData\Local\Temp\cds105-gateway\vercel. Đây là cache tạm, không phải nguồn lưu trữ lâu dài bắt buộc.

Sau deploy phải kiểm tra alias công khai; trạng thái READY hoặc metadata deploymentProtection từ CLI không thay thế kiểm tra HTTP thực tế.

## 8. Quy trình di chuyển máy cầu nối

1. Ghi lại origin, khóa đi kèm, deployment Vercel, task và rule firewall hiện tại; lưu rollback trong thư mục bảo vệ.
2. Kiểm tra SSH đúng máy và đường mạng của máy mới theo mục 4.
3. Cho phép riêng IP nguồn mới tới Odoo, chưa xóa quyền máy cũ.
4. Dựng proxy và connector trên máy mới. Nên dùng tunnel và originToken mới để kiểm tra độc lập.
5. URL tunnel mới không khóa phải trả 403; kiểm tra riêng với khóa phải nhận đúng trang khảo sát 200.
6. Sinh cấu hình Vercel bằng origin và khóa mới; deploy đúng project production.
7. Kiểm tra toàn bộ mục 9 qua production alias.
8. Dừng/disable task trên máy cũ và dừng đúng native child process còn sót; kiểm tra website lại.
9. Restart task trên máy mới, kiểm tra khả năng phục hồi.
10. Cập nhật gateway-status.json và tài liệu với IP, hostname, origin, deployment, thời điểm kiểm tra.
11. Chỉ gỡ rule IP cũ/dọn rollback khi đã chắc chắn không dùng nữa.

Di chuyển VPS Odoo cần quy trình riêng cho database và filestore; các bước này chỉ di chuyển cầu nối.

## 9. Nghiệm thu

| Phép thử | Kết quả |
| --- | --- |
| Máy mới gọi Odoo .103:8079 | 200, đúng trang |
| cloudflared /ready | 200 |
| Log connector | Registered tunnel connection |
| Tunnel URL không khóa | 403 |
| Vercel /khao-sat | 200, có form |
| Vercel /web/login | 200, có form đăng nhập |
| CSS/JS trang tham chiếu | 200, đúng loại nội dung |
| GET form rồi POST thiếu thông tin với cùng cookie/CSRF/form_token/period_id | 400 lỗi xác thực dữ liệu tiếng Việt, không phải Session expired/Invalid CSRF |
| POST thiếu thông tin | Không tạo phiếu khảo sát |
| Backend/xuất dữ liệu khi chưa đăng nhập | Yêu cầu đăng nhập hoặc từ chối |
| Tắt cầu nối cũ | Website vẫn hoạt động |
| Restart task máy mới | Tunnel phục hồi, website vẫn hoạt động |

Không tạo hồ sơ công dân giả trên production để smoke test. Đăng nhập quản trị bằng mật khẩu hiện tại của chủ tài khoản; không xuất credential khỏi VPS để thử tự động.

Kết quả đã đạt khi chuyển PC → .105: khảo sát/đăng nhập 200; ba tài nguyên giao diện 200; POST không hợp lệ cùng phiên trả 400; origin không khóa 403; restart task phục hồi; PC cũ đã disable. Chưa reboot toàn máy .105 trong lần triển khai này, không ghi nhận một phép thử reboot chưa diễn ra.

## 10. Vận hành và chẩn đoán

Kiểm tra nhanh trên .105:

~~~powershell
Get-ScheduledTask -TaskName CongDanSoGatewayBootstrap,CongDanSoGatewayTunnel | Select-Object TaskName,State
Invoke-WebRequest http://127.0.0.1:18106/ready -UseBasicParsing -TimeoutSec 5
Invoke-WebRequest http://10.77.160.103:8079/khao-sat -UseBasicParsing -TimeoutSec 10
~~~

Restart đúng bộ cầu nối trên .105:

~~~powershell
& C:\CongDanSoGateway\restart-gateway.ps1 -GatewayDirectory C:\CongDanSoGateway
~~~

Stop-ScheduledTask có thể chỉ dừng PowerShell cha, để lại node.exe/cloudflared.exe. Script restart xác định đúng connector theo ExecutablePath và Node theo đường dẫn bootstrap.cjs trong CommandLine. Không taskkill toàn bộ Node/cloudflared của máy.

Script cần metadata.vps=10.77.160.103. Nếu task đã Disabled phải Enable-ScheduledTask trước; restart script không tự enable.

| Triệu chứng | Kiểm tra |
| --- | --- |
| Vercel 530 | Connector đăng ký chưa, origin đúng chưa, task/mạng máy cầu nối còn hoạt động không |
| Proxy 403 | Khóa Vercel và proxy có khớp, request transform có set header đúng |
| Proxy 502 | Đường tới .103:8079, firewall, Odoo/container |
| Bootstrap cấp cấu hình 404 | quick-service có lặp /tunnel; apiPath/phương thức POST |
| Task thoát ngay | Đường dẫn, runtime, ACL, stderr PowerShell 5.1, LastTaskResult |
| Task Running nhưng web hỏng | /ready, log đăng ký, HTTP từ ngoài; Running chưa đủ |
| Session expired / Invalid CSRF | Cookie, Host/HTTPS, proxy_mode, rewrite, cache; không tắt CSRF |
| API timeout dù browser mở được | Đúng runtime, POST, DNS và tài khoản SYSTEM |
| TCP 7844 thông nhưng tunnel lỗi | TLS, SNI, DNS, giao thức, phần mềm lọc mạng, đăng ký thật |

Khi chia sẻ log chỉ lấy các dòng cần thiết, che secret. Không in nguyên private config hoặc log connector.

Bài học đã gặp:

- .103 chạy Odoo tốt nhưng chưa đăng ký native tunnel được trong các lần thử; có lỗi DNS SRV và timeout. Node TCP/TLS từng thông nên không kết luận mọi kết nối 7844 đều bị chặn.
- .86 có lúc công cụ Windows phân giải DNS được nhưng connector/API và DNS của tiến trình vẫn timeout; chưa chứng minh tunnel chạy thành công.
- .105 đạt cả Cloudflare và Odoo sau khi thêm rule firewall đúng IP.
- PC cũ lưu cầu nối ở C:\Users\Admin\AppData\Local\CongDanSoGateway; task đã disable. Không tự bật lại chỉ vì thấy file cũ.

## 11. Rollback

Luôn lưu **origin và khóa đi cùng nhau**, cùng deployment cũ trước khi chuyển. Không trộn origin mới với khóa cũ.

1. Bật lại cầu nối cũ và xác minh /ready; nếu Disabled, enable cả hai task rồi restart với đúng GatewayDirectory.
2. Deploy lại cấu hình Vercel dùng origin + khóa cũ, hoặc rollback deployment sau khi kiểm tra origin cũ vẫn hoạt động.
3. Kiểm tra khảo sát, đăng nhập, tài nguyên, phiên/CSRF qua alias.
4. Dừng bộ cầu nối mới nếu cần; chỉ dừng đúng tiến trình của nó.
5. Không xóa database/volume, reset admin hoặc rollback mã nghiệp vụ để xử lý lỗi riêng của cầu nối.

Origin PC cũ: https://disks-canal-surprised-template.trycloudflare.com. Chỉ dùng lại nếu connector/cache cũ còn hợp lệ và đã kiểm tra. URL cũ không được bảo đảm luôn sống.

## 12. Giới hạn và hướng nâng cấp

Đang dùng Quick Tunnel và cache credentials để reconnect. Giữ cùng hostname sau restart đã được kiểm tra tại lần triển khai này, không phải bảo đảm dài hạn.

Theo [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/), cơ chế này phục vụ thử nghiệm/phát triển, không có bảo đảm uptime. Khi có tên miền và tài khoản quản lý phù hợp, nên chuyển sang tunnel được quản lý với hostname cố định.

Cloudflare có [hỗ trợ Windows Service](https://developers.cloudflare.com/tunnel/features/locally-managed-tunnels/as-a-service/windows/), khác hai Scheduled Task hiện dùng. Khi chuyển phải xử lý đường dẫn/tài khoản/secret và tránh chạy connector trùng ngoài ý muốn.

Cache không khắc phục việc nhà cung cấp thu hồi tunnel hoặc thay đổi API. Khi cần cấp origin mới, thực hiện quy trình chuyển có kiểm tra và rollback.

## 13. Câu giao việc cho AI tiếp theo

> Đọc docs/HUONG_DAN_CAU_NOI_HE_THONG.md trong D:\Software\congdanso. Odoo nằm tại 10.77.160.103:8079; cầu nối hiện chạy trên 192.168.110.105 bằng hai Scheduled Task SYSTEM trong C:\CongDanSoGateway; Vercel project vnptbpc/congdanso-binhphuoc. Kiểm tra trạng thái thực tế trước khi thao tác. Nếu chuyển máy, dựng và kiểm tra máy mới trước, giữ rollback, chuyển Vercel rồi mới dừng máy cũ. Không xuất secret hoặc thay đổi dữ liệu Odoo chỉ để sửa kết nối.
# Triển khai mã nguồn từ Git (cập nhật 06/11/2026)

- Repository private chính thức: https://github.com/quandxbp/congdanso, nhánh `main`.
- Từ nay production phải pull Git và rebuild image; không ZIP/SCP/copy addon để phát hành.
- Checkout trên VPS ứng dụng: `C:\congdanso\source`.
- Dùng deploy key chỉ đọc repository này, qua `ssh.github.com:443`; không dùng token cá nhân hoặc cấp quyền push cho VPS.
- Sau kiểm thử local, commit/push và lấy full SHA đã duyệt. Khi người dùng yêu cầu triển khai production, chạy script trong checkout: `deploy\production\Deploy-FromGit.ps1 -Commit FULL_SHA`; thêm `-BuildOnly` nếu chỉ build thử, hoặc `-Migration deploy/production/migrations/RELEASE.py` khi có migration đã kiểm thử.
- Nếu script triển khai thay đổi, pull `main` trước rồi mới chạy script mới. Chi tiết trong `deploy/production/README.md` của repository.
- Script sao lưu database/filestore/Compose, giữ image cũ, gắn commit vào image và kiểm tra revision sau khi tái tạo web. Giữ nguyên named volumes; tái tạo anonymous volume addon khi đổi image.
- Vẫn yêu cầu cho phép production riêng cho từng lần; push Git không tự động deploy. Các script deploy ZIP/copy file cũ không còn là quy trình phát hành.

