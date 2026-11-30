# Đặc tả Kỹ thuật & Báo cáo Tổng hợp — Điều phối Gửi bù Dữ liệu trên iFogSim2 (Đề tài 2, HK261)

Tài liệu hợp nhất duy nhất cho toàn bộ dự án **Đề tài 2 — Mô phỏng và so sánh các chính sách điều phối gửi bù dữ liệu cơ bản trên iFogSim2** (HK261): đặc tả mô hình mô phỏng, bốn chính sách điều phối và cách mở rộng, khung tự kiểm chứng (`SelfTest`), bản gương trực quan trên trình duyệt (`web/`), thiết kế thí nghiệm và phương pháp thống kê, toàn bộ kết quả thực nghiệm (1.040 lần chạy: 800 lần grid chính + 240 lần tổ hợp `storm × ρ`), hướng dẫn tái lập/demo, và phụ lục lịch sử rà soát.

> Các bảng số liệu sinh tự động bằng script nằm tại [`analysis/STATS.md`](../analysis/STATS.md), [`analysis/CROSSING.md`](../analysis/CROSSING.md) và [`analysis/tables.md`](../analysis/tables.md); dữ liệu thô nằm trong `results/`.

---

## Mục lục

1. [Tổng quan dự án & Ánh xạ yêu cầu Đề tài 2 (HK261)](#1-tổng-quan-dự-án--ánh-xạ-yêu-cầu-đề-tài-2-hk261)
2. [Đặc tả mô hình mô phỏng](#2-đặc-tả-mô-hình-mô-phỏng)
3. [Bốn chính sách điều phối & Hướng dẫn mở rộng thêm chính sách](#3-bốn-chính-sách-điều-phối--hướng-dẫn-mở-rộng-thêm-chính-sách)
4. [Bộ khung tự kiểm chứng (`SelfTest`)](#4-bộ-khung-tự-kiểm-chứng-selftest)
5. [Giao diện mô phỏng trực quan trên trình duyệt (`web/`)](#5-giao-diện-mô-phỏng-trực-quan-trên-trình-duyệt-web)
6. [Thiết kế thí nghiệm & Phương pháp thống kê](#6-thiết-kế-thí-nghiệm--phương-pháp-thống-kê)
7. [Kết quả thực nghiệm & Chọn chính sách theo điều kiện](#7-kết-quả-thực-nghiệm--chọn-chính-sách-theo-điều-kiện)
8. [Hướng dẫn chạy, tái lập và kịch bản demo](#8-hướng-dẫn-chạy-tái-lập-và-kịch-bản-demo)
9. [Phụ lục: Lịch sử rà soát độc lập 15 phát hiện lỗi](#9-phụ-lục-lịch-sử-rà-soát-độc-lập-15-phát-hiện-lỗi)

---

## 1. Tổng quan dự án & Ánh xạ yêu cầu Đề tài 2 (HK261)

### 1.1 Bài toán

Khi một máy chủ biên mất kết nối tới trung tâm tiếp nhận, dữ liệu phát sinh trong thời gian gián đoạn phải lưu lại tại bộ đệm biên (tồn đọng). Khi đường truyền khôi phục, lượng tồn đọng này phải **gửi bù** song song với luồng *dữ liệu mới* vẫn tiếp tục sinh ra. Cả hai luồng cùng tranh một nút cổ chai duy nhất là năng lực tiếp nhận `C` của trung tâm. Chính sách điều phối quyết định mỗi chu kỳ gửi bao nhiêu đơn vị và ưu tiên cho biên nào, tức là đánh đổi trực tiếp giữa độ trễ của dữ liệu mới và tốc độ xả tồn đọng.

### 1.2 Ánh xạ đầu ra theo đề bài

| Yêu cầu của Đề tài 2 | Thành phần đáp ứng trong repo |
|---|---|
| Khung mô phỏng iFogSim2 dùng lại được, kèm hướng dẫn thêm chính sách | `sim/src/backfill/**`, Mục 2–4 của tài liệu này |
| Bộ kết quả đo của 4 chính sách trên nhiều kịch bản (3 trục khảo sát + storm) | `results/runs/` (200 lần chạy, kèm tick CSV), `results/replications/` (600 lần chạy seed 5–19), `results/crossing/` (240 lần chạy `storm × ρ`) |
| Báo cáo phân tích ưu/nhược điểm theo miền tải | Mục 6–7 của tài liệu này, [`analysis/STATS.md`](../analysis/STATS.md), [`analysis/CROSSING.md`](../analysis/CROSSING.md) |
| Trình diễn trực quan & tái lập | [`web/index.html`](../web/index.html), [`sim/demo.ps1`](../sim/demo.ps1), [`sim/demo.sh`](../sim/demo.sh), Mục 8 |

### 1.3 Cấu trúc mã nguồn và yêu cầu môi trường

* **Yêu cầu bắt buộc:** **JDK 21+** (do `iFogSim2-vendor` dùng API `SequencedCollection` / `List.getLast()`). Các script `sim/build.*` và `sim/run.*` ưu tiên tìm JDK ở `tools/jdk-21.0.12.1+1` (nếu có, bị gitignore vì ~500 MB), sau đó tới `JAVA_HOME`, rồi `javac`/`java` trên `PATH`.
* **Tùy chọn (phân tích thống kê & test web):** Python 3 với các gói trong [`analysis/requirements.txt`](../analysis/requirements.txt) (`numpy`, `scipy`, `matplotlib`) và Node.js. Lưu ý: nếu một thư mục cha trên Windows chứa `package.json` với `"type": "module"`, chạy test web từ bản copy ngoài thư mục đó (xem Mục 5.7).

```text
iFogSim2-vendor/        mã nguồn gốc Cloudslab/iFogSim2 (giữ nguyên)
sim/                    khung mô phỏng Java (javac thuần, không Maven)
  build.ps1 / build.sh  biên dịch vendor (cache) + backfill vào sim/build/
  run.ps1 / run.sh      driver chạy đơn, chạy grid, và chạy SelfTest
  demo.ps1 / demo.sh    driver trình diễn kết quả / chạy nhanh / mở web
  src/backfill/         model, devices, controllers, policies, metrics, runners
web/                    bản gương mô phỏng trực quan trên trình duyệt (JS thuần)
  index.html / style.css / engine.js / app.js
  test/engine_test.js / test/variants_test.js
analysis/               script Python hậu xử lý và thống kê
  stats.py              phân tích 800 lần chạy -> analysis/stats/*, STATS.md, figures/
  crossing.py           phân tích storm × ρ -> analysis/crossing/*, CROSSING.md
  analyze.py            bảng tóm tắt 5 seed đầu -> analysis/tables.md, figures/
results/
  runs/                 200 lần chạy (seed 0–4, có *_run.csv và *_tick.csv)
  replications/         600 lần chạy bổ sung (seed 5–19, chỉ *_run.csv)
  crossing/             240 lần chạy tổ hợp storm × ρ (seed 0 có tick, seed 1–19 run CSV)
  summary_runs.csv      tổng hợp 800 lần chạy chính
docs/TECHNICAL_SPEC.md  tài liệu đặc tả kỹ thuật và báo cáo tổng hợp này
```

---

## 2. Đặc tả mô hình mô phỏng

Mô hình dưới đây được thực thi thống nhất từng bước bởi cả khung Java/iFogSim2 (`sim/`) lẫn bản gương trình duyệt (`web/`).

### 2.1 Kiến trúc hệ thống & Mô hình đơn vị rời rạc

* **Topology:** `N` máy chủ biên (`EdgeServerDevice`) thu thập dữ liệu cảm biến và gửi về **một trung tâm tiếp nhận duy nhất** (`CentralReceiverDevice`) qua đường lên dùng chung có năng lực tối đa `C` (đơn vị/giây).
* **1 đơn vị dữ liệu = 1 tuple:** Trong Java là một lần truyền stream qua North pipe của iFogSim2 (`tupleNwLength = 1000` B, `tupleCpuLength = 10` MI tại trung tâm, băng thông uplink `5 Mb/s` = 0.2 ms/tuple + độ trễ truyền `10 ms`, tái sử dụng hàng đợi `updateNorthTupleQueue` và sự kiện `RELEASE` gốc của iFogSim2).
* **Lưu lượng sinh tại mỗi biên:** Biên `i` sinh dữ liệu mới theo **quá trình Poisson với tốc độ `λ_i`**, thỏa mãn `Σ λ_i = ρ · C`, trong đó `ρ` là hệ số tải (`loadFactor`). Với `ρ < 1`, trung tâm đủ năng lực xử lý trung bình; với `ρ > 1`, hệ thống quá tải thường trực kể cả khi không mất kết nối.
* **Phân bổ tải giữa các biên (`ImbalanceMode`):**

| Chế độ | Công thức `λ_i` |
|---|---|
| `EVEN` | `ρ · C / N` (các biên chia đều) |
| `ZIPF` | Tỷ lệ với `1 / (1 + i)^α` (mặc định `α = 1.0`) |
| `DOMINANT` | Biên `0` mang tỷ trọng `dominantShare = 0.6` (60% toàn tải); phần còn lại chia đều cho `N − 1` biên khác (nếu `N = 1` thì biên `0` mang 100%) |

### 2.2 Phân loại dữ liệu & Cơ chế truyền tải

Tại thời điểm sinh `t_gen`, mỗi đơn vị dữ liệu được phân loại **dựa trên trạng thái kết nối lúc sinh** của biên đó:

* **Dữ liệu mới (`new data`):** Sinh ra khi đường truyền đang **kết nối (UP)** → vào hàng đợi tươi `Qn`.
* **Dữ liệu gửi bù (`backfill data`):** Sinh ra khi đường truyền đang **gián đoạn (DOWN)** → vào hàng đợi tồn đọng `Qb`.

Hai loại dữ liệu có kích thước và xử lý vật lý hoàn toàn giống nhau sau khi sinh; chỉ có **chính sách điều phối** quyết định ranh giới phục vụ giữa `Qn` và `Qb`.

* **Token bucket của trung tâm:** Mỗi chu kỳ quyết định `ΔT` (`decisionInterval = 0.1 s`), bộ lập lịch (`SchedulerEntity`) nhận ngân sách `tokens = max(1, round(C · ΔT))`. Với `C = 1200` u/s và `ΔT = 0.1` s ⇒ **120 token/tick**.
* **Tách biệt quyết định và thực thi:** Lệnh `sendUp()` ở máy chủ biên chỉ đẩy tuple vào bộ đệm cục bộ. Mỗi tick, bộ lập lịch truyền cho chính sách danh sách `EdgeQueueView` chỉ đọc nhưng cập nhật trực tiếp (mỗi lần `grant` lập tức rút đơn vị khỏi view để lần đọc kế thấy phần tử đầu hàng đợi mới): gồm trạng thái kết nối, thời điểm sinh phần tử đầu hàng đợi và số lượng trong `Qn`/`Qb`. Chính sách tự tính phân bổ qua `AllocationSink.grant(...)`, và bộ lập lịch thực thi nguyên văn quyết định đó qua North pipe của iFogSim2. **Bộ lập lịch không bao giờ ghi đè quyết định của chính sách, và chính sách không bao giờ can thiệp đường truyền.**

### 2.3 Mô-đun gián đoạn mạng (`OutageController`)

| Chế độ (`OutageMode`) | Hành vi chi tiết |
|---|---|
| `SCATTERED` (rải rác) | Mỗi biên có đồng hồ độc lập: thời gian kết nối (up-spell) theo phân bố mũ (quá trình rơi Poisson), thời gian mất kết nối (down-spell) theo phân bố log-normal với hệ số biến thiên `downCV = 0.8` (đuôi nặng: hiếm có đợt đứt dài). **Mỗi biên có cặp tham số riêng:** tần suất rơi rải tuyến tính quanh trung bình toàn cụm `dropRatePerEdge = 0.01/s` (biên `0` rơi nhiều nhất ×1.5, biên `N−1` ít nhất ×0.5 với `outageRateSpread = 0.5`), còn thời gian đứt trung bình rải ngược chiều quanh `downMean = 20 s` (biên `0` hồi nhanh nhất ×0.85, biên `N−1` chậm nhất ×1.15 với `outageDownSpread = 0.3`). Cả hai trung bình toàn cụm giữ nguyên đúng cấu hình; vì hai dốc ngược chiều (biên rơi nhiều hồi nhanh), thời gian chết kỳ vọng toàn cụm giảm nhẹ so với mô hình đồng nhất (−6.2% ở `N=6`, −7.4% ở `N=4`, −5.0% ở `N=16`). Đặt `spread = 0` để về mô hình đồng nhất cũ. |
| `COHORT` (`storm`, bão tái kết nối) | Cứ mỗi `cohortPeriod = 120 s`, một nhóm `round(cohortFraction · N)` biên (mặc định `0.5·N` = 3/6 biên, bốc ngẫu nhiên trong các biên đang kết nối; nếu ít hơn thì lấy hết) rơi **tại cùng một thời điểm**. Mỗi biên trong nhóm phục hồi theo log-normal trung bình `20 s`, `cohortCV = 0.15`, nên nhiều biên tái kết nối dồn dập trong một cửa sổ ngắn. Đây là sự kiện toàn cụm nên không áp dụng per-edge spread. **Mặc định (`cohortStormsOnly = true`):** biên đã hồi phục giữ kết nối cho tới khi bị storm sau chọn lại, tạo đúng một chuỗi gián đoạn mỗi biên (khớp bản web). Khi đặt `cohortStormsOnly = false`: biên hồi phục sau storm sẽ chờ `cohortScatterDelay` giây (mặc định `90 s`) rồi tiếp tục đồng hồ `SCATTERED` riêng; nếu có storm mới ập tới, epoch của biên tăng lên để hủy sự kiện rải rác cũ, bảo đảm mỗi biên luôn chỉ có đúng một chuỗi gián đoạn. |

* **Phân phối thời lượng cấu hình được (Java):** Tham số `upSpellDist` (mặc định `EXPONENTIAL`) và `downSpellDist` (mặc định `LOGNORMAL`) hỗ trợ `EXPONENTIAL` (cv 1), `LOGNORMAL`, `UNIFORM` (`cv ≤ 1/√3 ≈ 0.577`) và `DETERMINISTIC` (`cv = 0`), giữ nguyên kỳ vọng đã cấu hình.
* **Tính công bằng & tất định theo seed:** Luồng gián đoạn (`seed·8191 + 101`) được gieo hạt độc lập với luồng sinh dữ liệu từng cảm biến (`seed·1000003 + i·131 + 17`), bảo đảm cùng `(scenario, seed)` thì cả bốn chính sách thấy **cùng luồng đến và cùng dòng thời gian gián đoạn**.

### 2.4 Chỉ số đo & Quy ước đo lường

* **Theo từng tick (0.1 s, file `*_tick.csv`):** `t`, `grantedNew`, `grantedBack`, `down`, `backlogNewTot`, `backlogBackTot`.
* **Theo từng lần chạy (32 cột, file `*_run.csv`):**
  * `genNew`, `genBack`, `delivNew`, `delivBack`, `leftNew`, `leftBack`: tổng đơn vị sinh ra / đã giao / còn lại cuối cửa sổ (bảo toàn `deliv + left = gen`).
  * Độ trễ (`arrivalTime − genTime`, tính trên các đơn vị đã giao): `Mean`, `P50`, `P95`, `P99` riêng cho dữ liệu mới và dữ liệu bù.
  * `backlogArea` (tích phân đơn vị·thời gian), `backlogPeak` (đỉnh tồn đọng).
  * `outages`, `restoresWithBacklog`, `drains`, `drainMean`, `drainMax`.
  * `jainBackfill`: chỉ số công bằng Jain trên **tỷ lệ `delivBack_i / genBack_i` của từng biên** (`Σx_i)^2 / (k · Σx_i^2)` trên các biên có `genBack_i > 0`; biên bị bỏ đói có tỷ lệ 0 vẫn giữ trong mẫu; nếu không giao được gì trên toàn cụm thì trả về `1.0`.

**Quy ước đo (áp dụng đồng nhất cho cả 4 chính sách):**
1. Snapshot cuối tick (cho `backlogArea`/`backlogPeak`) chụp **sau** khi cấp phát trong tick đó — tối đa `tokens` (120) đơn vị đã được rút ra khỏi hàng đợi nên đỉnh thực tế cao hơn tối đa ~120 đơn vị (sai lệch giống nhau ở mọi chính sách).
2. Bộ đếm `outages` tính từ `t = 0`, gồm cả giai đoạn khởi động `0–50 s` (trong warmup chưa có dữ liệu nên `restoresWithBacklog = 0`, không ảnh hưởng thống kê xả).
3. Đồng hồ đo một lần xả (`drainStart`) khởi động mỗi lần `LINK_UP` kèm tồn đọng; nếu biên đứt lại trước khi xả cạn về `0`, lần phục hồi sau ghi đè `drainStart` — chỉ các đợt xả hoàn tất trọn vẹn từ lần phục hồi gần nhất mới tính vào `drainMean`/`drainMax`.
4. Cửa sổ chạy kết thúc ở `warmup + simDuration + 5 s` (`50 + 600 + 5 = 655 s` ở Java grid); do phân phối log-normal có đuôi dài, một biên có thể vẫn mất kết nối tới hết giờ (`leftBack = backlogPeak`).

### 2.5 Bảng tham số mặc định (`SimParams`)

| Tham số (`SimParams`) | Giá trị mặc định | Ghi chú |
|---|---|---|
| `numEdges` (`N`) | `6` | Số máy chủ biên |
| `loadFactor` (`ρ`) | `0.7` | Tải dữ liệu mới = `ρ · C` |
| `centerCapacity` (`C`) | `1200` u/s | Năng lực tiếp nhận trung tâm |
| `decisionInterval` (`ΔT`) | `0.1` s | Chu kỳ lập lịch (`120` token/tick) |
| `imbalance` | `EVEN` | Tùy chọn: `EVEN`, `ZIPF` (`α=1.0`), `DOMINANT` (`0.6`) |
| `outageMode` | `SCATTERED` | Tùy chọn: `SCATTERED`, `COHORT` |
| `dropRatePerEdge` | `0.01`/s | Trung bình toàn cụm; spread `outageRateSpread = 0.5` |
| `downMean`, `downCV` | `20 s`, `0.8` | Trung bình toàn cụm; spread `outageDownSpread = 0.3` |
| `upSpellDist`, `downSpellDist` | `EXPONENTIAL`, `LOGNORMAL` | Phân phối thời gian kết nối / mất kết nối |
| `cohortPeriod`, `cohortFraction`, `cohortCV` | `120 s`, `0.5`, `0.15` | Chỉ áp dụng khi `COHORT` (bão đồng loạt) |
| `cohortStormsOnly`, `cohortScatterDelay` | `true`, `90 s` | `false` bật lại nhịp `SCATTERED` sau khi chờ |
| `rateLimitFactor` (`R/C`), `backfillQuotaFactor` (`q/C`) | `0.5`, `0.05` | Tương ứng `60` và `6` token/tick |
| Warmup / Data window | `50 s` / `600 s` (Java); `5 s` / `300 s` (Web) | Java cộng thêm `5 s` đuôi |
| `seed` (gốc) | `42` | Gieo hạt cảm biến `seed·1000003 + i·131 + 17` |

---

## 3. Bốn chính sách điều phối & Hướng dẫn mở rộng thêm chính sách

### 3.1 Ngữ nghĩa bốn chính sách chuẩn

Mọi chính sách nhận cùng `tokens`, `List<EdgeQueueView>`, `AllocationSink` và `SimParams`: không bao giờ cấp cho biên đang đứt link, không vượt quá `tokens`, giữ thứ tự sinh bên trong từng nhóm, và các hệ số `rateLimitFactor`, `backfillQuotaFactor` phải thuộc `[0, 1]` (`SchedulerEntity` kiểm tra trước khi chạy).

| Key | Tên chính sách | Quy tắc cấp phát mỗi tick (`tokens = 120`) |
|---|---|---|
| `fifo` | **FIFO** (thứ tự sinh toàn cục) | Phục vụ theo thứ tự thời gian phát sinh trên toàn bộ hàng đợi của các biên đang kết nối. Sau khi tái kết nối, tồn đọng cũ nằm ở đầu hàng nên **dữ liệu mới xếp sau tồn đọng** cho tới khi xả xong. |
| `rr` | **Round-robin** (chia vòng) | Chia đều ngân sách cho các biên đang kết nối và có dữ liệu (bỏ qua biên đứt hoặc rỗng), có con trỏ xoay vòng tránh thiên vị biên đầu. Mỗi biên rút theo thứ tự thời gian gộp hai hàng đợi (`drainEdgeMerged`). **Phần ngân sách một biên không dùng hết được chia lại cho các biên còn dữ liệu** (không bỏ phí token). |
| `ratelimit` | **Rate-limit** (tốc độ bù cố định) | Dành trước `R = ⌊C · ΔT · rateLimitFactor⌋` (`0.5·C = 600` u/s = `60` token/tick) cho dữ liệu bù (cũ nhất trước) bất kể tồn đọng lớn hay nhỏ; phần token còn dư (kể cả khi `Qb` dùng không hết) chuyển cho dữ liệu mới. |
| `newfirst` | **New-first** (ưu tiên dữ liệu mới) | Giữ trước hạn mức nhỏ cố định `q = ⌊C · ΔT · backfillQuotaFactor⌋` (`0.05·C = 60` u/s = `6` token/tick, không vượt quá `tokens`) cho dữ liệu bù để không bị luồng dữ liệu mới nhấn chìm hoàn toàn; ưu tiên phần lớn ngân sách còn lại cho dữ liệu mới trước khi tận dụng token dư (nếu có) cho dữ liệu bù. |

### 3.2 Hướng dẫn thêm một chính sách mới

Các file chính sách nằm tại [`sim/src/backfill/policy/`](../sim/src/backfill/policy/):
* `SchedulingPolicy.java` — interface và các hàm dùng chung: `drainOldestGlobal(edges, sink, limit, Queue.NEW|BACK|BOTH)` và `drainEdgeMerged(view, limit, sink)`.
* `FifoPolicy.java`, `RoundRobinPolicy.java`, `RateLimitPolicy.java`, `NewFirstPolicy.java`.

Một chính sách là hàm quyết định thuần, chỉ đọc `now`, `tokens`, `List<EdgeQueueView>` và gọi `sink.grant(edgeIndex, isNew, count)`. Ví dụ minh họa (chỉ mang tính minh họa cú pháp, **không** nằm trong bộ so sánh 4 chính sách và không biên dịch vào grid mặc định):

```java
package backfill.policy;

import java.util.List;
import backfill.SimParams;

/** Shortest-backlog-first: ưu tiên biên đang kết nối có tồn đọng lớn nhất. */
public class LargestBacklogFirst implements SchedulingPolicy {
    @Override public String key() { return "largest"; }
    @Override public String displayName() { return "Largest-backlog-first"; }
    @Override public String description() {
        return "Grants go to the connected edge with the largest accumulated backlog.";
    }

    @Override
    public void allocate(double now, double tokens, List<EdgeQueueView> edges,
                         AllocationSink sink, SimParams params) {
        int granted = 0;
        while (granted < tokens && SchedulingPolicy.anyData(edges)) {
            EdgeQueueView best = null;
            for (EdgeQueueView v : edges) {
                if (v.connected() && v.backCount() > 0
                        && (best == null || v.backCount() > best.backCount())) {
                    best = v;
                }
            }
            if (best == null) break;
            sink.grant(best.edgeIndex(), false, 1); // false = backfill
            granted++;
        }
    }
}
```

**Ba bước đăng ký & kiểm thử:**
1. Thêm `list.add(new LargestBacklogFirst());` vào `SchedulingPolicy.standardPolicies()`.
2. Chọn `key()` chữ thường ngắn, an toàn làm tên file (vd. `"largest"`). Nếu muốn thêm tham số mới, khai báo trong `SimParams` và sao chép trong `SimParams.shallow(...)` (giữ tham số tách biệt theo chính sách, không cấp thêm thông tin mà các chính sách khác không có).
3. *(Tùy chọn)* Thêm vào `Policies` trong [`web/engine.js`](../web/engine.js), `<option>` trong [`web/index.html`](../web/index.html) và `POLICY_COLORS` trong [`web/app.js`](../web/app.js).
4. Chạy `.\sim\run.ps1 test` (`SelfTest` tự động quét mọi chính sách trong `standardPolicies()`), rồi chạy thử:
   ```powershell
   .\sim\run.ps1 run  -Policy largest -Scenario base -Seed 0
   .\sim\run.ps1 grid -Policy largest -Seeds 5
   ```

---

## 4. Bộ khung tự kiểm chứng (`SelfTest`)

[`sim/src/backfill/run/SelfTest.java`](../sim/src/backfill/run/SelfTest.java) là đặc tả thực thi của khung mô phỏng (không cần JUnit), bảo đảm các chính sách được so sánh công bằng và pipeline đo không thất thoát dữ liệu.

* **Cách chạy:**
  * `.\sim\run.ps1 test` — chế độ mặc định (Part A + Part B trên `base` rút gọn + Part C), chạy ~1 phút.
  * `java -Xmx2g -cp <classpath> backfill.run.SelfTest fast` — chỉ Part A (< 1 s).
  * `java -Xmx2g -cp <classpath> backfill.run.SelfTest full` — thêm Part B trên `storm`, `storm + scattered` (`cohortStormsOnly = false`), `rho1.1`, và `DOMINANT` (seed 23).
* **Mã thoát:** `0` = mọi kiểm tra cứng (hard checks) đều đạt; `1` = thất bại ở check lỗi đầu tiên; `2` = sai tham số. Các cảnh báo định tính chỉ in `WARN`, không làm fail build.

| Tầng | Nội dung kiểm chứng |
|---|---|
| **Part A** (hợp đồng chính sách, hàng đợi tổng hợp) | **A1:** ca mẫu cố định (biên 0 tái kết nối với 500 backlog, biên 1–3 có 200 dữ liệu mới mỗi biên) phải cho chính xác `(backfill, new)`: `fifo (120,0)`, `rr (30,90)`, `ratelimit (60,60)`, `newfirst (6,114)`. **A2:** 2.000 trạng thái ngẫu nhiên kiểm tra không cấp cho biên đứt, không vượt `tokens`, không over-grant, đúng thứ tự sinh và quy tắc từng chính sách. **A3:** 500 trạng thái ngân sách hẹp (`1–12` token < `R=60`, `q=6` tại `newfirst`/`ratelimit` vẫn phải tôn trọng `min(cap, tokens)`). **A4:** từ chối `rateLimitFactor`/`backfillQuotaFactor` ngoài `[0, 1]` hoặc `NaN`. |
| **Part B** (bất biến đầu–cuối trên iFogSim2) | **B1 Cùng đầu vào:** `genNew/genBack`, `outages`, `restoresWithBacklog`, `dataStart/dataEnd`, `N`, `seed` y hệt giữa 4 chính sách. **B2 Bảo toàn:** `delivered + left = generated` riêng cho mới và bù. **B3 Trần năng lực:** `delivered ≤ C·(dataEnd − dataStart) + tokens`. **B4 Tách biệt chính sách:** ít nhất 1 chính sách khác biệt ở `delivBack` hoặc `backDelayMean`. **B5 Tốc độ thực tế:** `ratelimit ≤ R`, `newfirst ≤ q` mỗi tick và thực sự chạm trần (tránh test rỗng). **B6 Khép kín grant–arrival & tick:** không có gói đến mà chưa cấp, bước tick đều `ΔT`, mọi kịch bản Part B phải có ít nhất 1 lần tái kết nối mang tồn đọng. |
| **Part C** (tính tất định) | Chạy lặp `round-robin` (chính sách nhạy cảm nhất với trạng thái con trỏ xoay) hai lần liên tiếp trong cùng JVM và khẳng định file `_run.csv` và `_tick.csv` trùng từng byte (`Files.mismatch == -1`). |

---

## 5. Giao diện mô phỏng trực quan trên trình duyệt (`web/`)

Thư mục [`web/`](../web/index.html) là **bản gương không phụ thuộc** của engine Java: mở trực tiếp `web/index.html` bằng trình duyệt (`file://`, không cần server hay npm).

### 5.1 Thành phần tệp

* [`web/index.html`](../web/index.html) — bố cục giao diện hai cột (bảng điều khiển trái | topology + 3 đồ thị + log phải).
* [`web/style.css`](../web/style.css) — giao diện thẻ sáng, bảng so sánh, vùng canvas.
* [`web/engine.js`](../web/engine.js) — bộ mô phỏng thuần JS (~420 dòng, chạy được cả headless): `Rng`, `EdgeQueue`, 4 chính sách, `Engine`, thống kê & chỉ số Jain.
* [`web/app.js`](../web/app.js) — nối UI, hoạt ảnh canvas, 3 biểu đồ thời gian thực, chế độ batch 4 chính sách và xuất CSV.
* [`web/test/engine_test.js`](../web/test/engine_test.js), [`web/test/variants_test.js`](../web/test/variants_test.js) — kiểm thử headless cho tính song song và bảo toàn.

### 5.2 Ánh xạ tham số & Tính năng chính

* **Scenario card:** `N ∈ {4, 6, 10, 16}`, `ρ ∈ {0.4, 0.7, 0.9, 1.1}`, `Imbalance (EVEN/ZIPF/DOMINANT)`, `Outage regime (SCATTERED/COHORT)`. Khi chọn `COHORT` sẽ hiện thêm lựa chọn `COHORT mode` (`storms-only` mặc định hoặc `storms + post-storm scattered` kèm ô `Post-storm scatter delay`, mặc định `90 s`).
* **Topology canvas:** mỗi máy chủ biên có LED trạng thái (xanh = kết nối, đỏ + nét đứt = mất kết nối), thanh xanh dương (`Qn`) và thanh cam (`Qb`), các hạt di chuyển về trung tâm (`1200 u/s`, `120/tick`).
* **Ba đồ thị thời gian thực:** (1) *Queued units* (nền đỏ đánh dấu khi có ít nhất một biên đứt), (2) *Granted transmissions* (cột chồng xanh/cam — thấy ngay dải cam phẳng `60/tick` của `ratelimit` và `6/tick` của `newfirst`), (3) *Delivery latency* (trung bình trượt 2 s).
* **Batch compare + Export:** nút **Run 4 policies (same seed)** chạy song song 4 chính sách cùng seed (~0.12 s cho cửa sổ 120 s), vẽ biểu đồ cột và xuất file CSV đúng định dạng 32 cột của Java (`compare_<scenario>_s<seed>.csv`) hoặc chuỗi tick (`*_tick.csv`).

### 5.3 Hợp đồng song song Java ↔ Web

| Thành phần Java (`sim/src/backfill/...`) | Thành phần Web (`web/engine.js`) |
|---|---|
| `SimParams` + `rateOfEdge` | `defaultConfig()` + `rateOfEdge` |
| `ExponentialDistribution` (gieo hạt từng cảm biến) | `Rng(seed·1000003 + i·131 + 17)` |
| `EdgeServerDevice` (`newQ`/`backQ`) | `EdgeQueue` |
| `SchedulingPolicy` + 4 class chính sách | `Policies.*.make()` + helper giống hệt |
| `SchedulerEntity.doTick()` | `Engine.tick()` |
| `OutageController` (`SCATTERED`, `COHORT` cả 2 chế độ con) | Cùng phân phối mũ/log-normal, 2 chế độ con `COHORT` (Web không cài thêm `UNIFORM`/`DETERMINISTIC`) |
| `UnitRegistry` | `Engine.summary()` |

> **Lưu ý khi chạy test web trên Windows:** Web sử dụng PRNG `mulberry32` thay cho `java.util.Random`, nên kết quả trùng cấu trúc và bất biến nhưng không trùng từng byte với Java. Nếu thư mục cha (ví dụ `Documents`) chứa `package.json` có `"type": "module"`, copy thư mục `web/` ra thư mục tạm ngoài đó rồi chạy:
> ```powershell
> $t = Join-Path $env:TEMP "web_test_copy"; Copy-Item -Recurse web $t
> node "$t\test\engine_test.js"; node "$t\test\variants_test.js"
> Remove-Item -Recurse -Force $t
> ```

---

## 6. Thiết kế thí nghiệm & Phương pháp thống kê

Ma trận thí nghiệm quét từng yếu tố quanh kịch bản gốc `base` (`N = 6`, `ρ = 0.7`, `EVEN`, `SCATTERED`), cộng thêm lưới tổ hợp `storm × ρ`:

| Trục khảo sát | Các kịch bản |
|---|---|
| Số lượng biên `N` | `N4`, `base` (`N = 6`), `N10`, `N16` |
| Mức tải `ρ` so với năng lực trung tâm `C` | `rho0.4`, `base` (`ρ = 0.7`), `rho0.9`, `rho1.1` (quá tải) |
| Chênh lệch tồn đọng giữa các biên | `base` (`EVEN`), `imbalance_zipf`, `imbalance_dominant` |
| Tái kết nối đồng loạt hay rải rác | `base` (`SCATTERED`), `storm` (`COHORT`, storms-only) |
| Tổ hợp `storm × ρ` (§7.11) | `storm_rho0.4`, `storm` (`ρ = 0.7`), `storm_rho0.9`, `storm_rho1.1` đặt cạnh `rho0.4`, `base`, `rho0.9`, `rho1.1` |

* **Số lần lặp & Đơn vị quan sát:** **20 lần lặp độc lập** mỗi ô (seed `0–19`, gồm 5 seed đầu ở `results/runs/` và 15 seed bổ sung ở `results/replications/`), tổng cộng **800 lần chạy** grid chính + **240 lần chạy** tổ hợp `storm × ρ` = **1.040 lần chạy**. Mỗi lần mô phỏng `655 s` (`50 s` khởi động + `600 s` cửa sổ đo + `5 s` dư). Mỗi lần chạy đóng góp đúng **một** quan sát độc lập cho mỗi chỉ số (tránh pseudo-replication từ độ trễ từng gói phụ thuộc nhau).
* **Số ngẫu nhiên chung (CRN) & Thang log:** Với cùng seed, cả 4 chính sách nhận cùng luồng sinh và cùng lịch gián đoạn, nên mọi so sánh cặp giữa chính sách A và B tính trên hiệu ghép cặp theo seed trên thang log: `D_r = log Y_r(A) − log Y_r(B) = log(Y_r(A) / Y_r(B))` (nếu có giá trị `0`, tự động chuyển sang hiệu thô `scale = raw` trong `pairwise.csv`). Thang log phản ánh đúng tác động nhân và khớp trực tiếp với tỷ số trung bình nhân `A/B` (kèm khoảng tin cậy 95%).
* **Lý do chọn `n = 20`:** Với `n = 5`, `t(0.975; 4) = 2.776` khiến khoảng tin cậy rộng gấp ~2.65× so với `n = 20` (`t(0.975; 19) = 2.093`), và kiểm định Wilcoxon hai phía có p nhỏ nhất là `2/2^5 = 0.0625 > 0.05` (không bao giờ bác bỏ được). Với `n = 20`, p nhỏ nhất của Wilcoxon giảm xuống `2/2^20 ≈ 2·10⁻⁶`.
* **Suy luận & Kiểm định:**
  * Ước lượng điểm: trung bình cộng kèm khoảng tin cậy `t` 95%, đối chiếu chéo bằng bootstrap BCa (`9.999` mẫu lặp, seed cố định trong `analysis/stats/cells.csv`).
  * Kiểm định toàn cục: **Friedman** (khối = seed) kèm hệ số đồng thuận **Kendall's W**.
  * So sánh từng cặp (6 cặp mỗi họ `kịch bản × chỉ số`): **paired t-test** trên `D = log(A/B)` và **Wilcoxon signed-rank**, cùng kiểm tra chuẩn **Shapiro–Wilk**, hiệu chỉnh đa so sánh **Holm–Bonferroni** trong từng họ 6 cặp (và kiểm tra bổ sung FDR toàn cục **Benjamini–Hochberg** trên cả 480 so sánh).
  * **Quy tắc kết luận thắng (ký hiệu `✓`):** Một chính sách chỉ được coi là **hơn hẳn** chính sách khác khi **cả paired t-test lẫn Wilcoxon đều có ý nghĩa sau hiệu chỉnh Holm** (`α = 0.05`) và cùng chiều với trung bình.
  * **Độ chính xác tương đối (Law & Kelton):** Báo cáo cả độ rộng tương đối cho giá trị tuyệt đối từng ô (`STATS.md` §5.1) lẫn tỷ số ghép cặp `A/B` (`STATS.md` §5.2).

---

## 7. Kết quả thực nghiệm & Chọn chính sách theo điều kiện

### 7.1 Cách đọc bảng kết quả

* Trong các bảng trung bình: **trung bình trên 20 lần lặp [khoảng tin cậy 95%]**. **Đậm** = trung bình tốt nhất; `✓` = hơn hẳn cả 3 chính sách còn lại; *nghiêng* = không phân biệt được với chính sách tốt nhất. Ký hiệu `↓` / `↑` chỉ chiều tốt hơn (thấp hơn / cao hơn).
* Hai khoảng tin cậy của từng ô có thể chồng lấn dù hai chính sách khác biệt rõ ràng vì biến động mạnh giữa các seed (ví dụ `backDelayMean` của FIFO ở `base` dao động `10.5–108 s` tùy số lần và độ dài đợt đứt). Luôn kết luận dựa trên các bảng **tỷ số ghép cặp theo seed** (`A/B − 1`).
* Trong bảng tỷ số: `(ns)` = không có ý nghĩa; `⁽ʷ⁾` = chỉ Wilcoxon có ý nghĩa; `⁽ᵗ⁾` = chỉ t-test có ý nghĩa. Chỉ các ô không kèm ký hiệu mới được tính là khác biệt vững.
* Số liệu đầy đủ cho mọi kịch bản và chỉ số nằm trong [`analysis/STATS.md`](../analysis/STATS.md) và [`analysis/CROSSING.md`](../analysis/CROSSING.md).

### 7.2 Tổng quan: chính sách tốt nhất trên 10 kịch bản

Viết tắt: NF = New-first, RR = Round-robin, RL = Rate-limit. `A = B` nghĩa là B không phân biệt được với A.

| kịch bản | Độ trễ dữ liệu mới, TB | Độ trễ dữ liệu mới, p95 | Độ trễ dữ liệu bù, TB | Độ trễ dữ liệu bù, p95 | Đỉnh tồn đọng | Thời gian xả tồn đọng, TB | Tỷ lệ dữ liệu bù đã giao | Công bằng Jain (dữ liệu bù) |
|---|---|---|---|---|---|---|---|---|
| `base` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | FIFO = RL = RR | RR ✓ | FIFO = RR = RL | RR = FIFO = RL |
| `N4` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | RR = FIFO = RL | RR ✓ | FIFO = RR = RL | FIFO = RR = RL |
| `N10` | NF ✓ | NF = RR | FIFO ✓ | FIFO ✓ | FIFO = RR = RL | RR ✓ | FIFO = RL = RR | FIFO = RL = RR |
| `N16` | NF ✓ | NF ✓ | RR = FIFO = RL | FIFO ✓ | RR = RL = FIFO | RR ✓ | FIFO = RL = RR | FIFO = RL = RR |
| `rho0.4` | NF = RL | NF = RL | FIFO ✓ | FIFO ✓ | FIFO = RR = RL | RR ✓ | FIFO = RR = RL | RR = FIFO = RL |
| `rho0.9` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | FIFO = RL = RR | RR ✓ | FIFO = RL = RR | FIFO = RR = RL |
| `rho1.1` | NF ✓ | NF ✓ | RL ✓ | RL ✓ | FIFO = RL | FIFO = RL = RR = NF | RL ✓ | RL = FIFO |
| `imbalance_zipf` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | FIFO = RL = RR | RR ✓ | FIFO = RR = RL | RR = FIFO = RL |
| `imbalance_dominant` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | FIFO = RL = RR | RR ✓ | FIFO = RR = RL | RR = FIFO = RL |
| `storm` | NF ✓ | NF ✓ | FIFO ✓ | FIFO ✓ | FIFO = RR = RL | RR ✓ | FIFO = RR = RL | FIFO = RR = RL |

Ba quy luật cốt lõi lặp lại ở gần như mọi kịch bản:
1. **New-first** cho độ trễ dữ liệu mới thấp nhất ở cả 10 kịch bản (ở `rho0.4`, Rate-limit ngang bằng).
2. **FIFO** cho độ trễ dữ liệu bù thấp nhất và hơn hẳn ở 8/10 kịch bản (hai ngoại lệ: `N16` tương đương với RR/RL, và `rho1.1` thua Rate-limit).
3. **Round-robin** xả tồn đọng nhanh nhất sau mỗi lần tái kết nối ở 9/10 kịch bản. Ở các chỉ số đỉnh tồn đọng, tỷ lệ giao và công bằng, FIFO/RR/RL hầu như tương đương nhau, còn New-first kém hơn rõ rệt.

### 7.3 Kịch bản gốc `base` (`N = 6, ρ = 0.7, EVEN, SCATTERED`)

| chỉ số | FIFO | Round-robin | Rate-limit | New-first | Friedman p (W) |
|---|---|---|---|---|---|
| Độ trễ dữ liệu mới, TB (s, ↓) | 0.837 [0.652; 1.02] | 0.421 [0.332; 0.511] | 0.394 [0.311; 0.478] | **0.072 [0.071; 0.073]** ✓ | <10⁻⁴ (0.93) |
| Độ trễ dữ liệu mới, p95 (s, ↓) | 4.46 [3.43; 5.50] | 1.37 [0.839; 1.90] | 1.86 [1.44; 2.28] | **0.107 [0.107; 0.107]** ✓ | <10⁻⁴ (0.93) |
| Độ trễ dữ liệu bù, TB (s, ↓) | **22.0 [12.1; 31.9]** ✓ | 23.0 [15.7; 30.3] | 23.5 [15.8; 31.3] | 181 [159; 203] | <10⁻⁴ (0.87) |
| Độ trễ dữ liệu bù, p95 (s, ↓) | **63.8 [29.5; 98.1]** ✓ | 67.3 [32.3; 102] | 66.9 [32.0; 102] | 343 [300; 387] | <10⁻⁴ (0.90) |
| Đỉnh tồn đọng (đơn vị, ↓) | **16 006 [11 230; 20 781]** | *16 150 [11 410; 20 889]* | *16 075 [11 312; 20 838]* | 47 473 [38 908; 56 038] | <10⁻⁴ (0.81) |
| Thời gian xả tồn đọng, TB (s, ↓) | 7.34 [6.71; 7.98] | **6.65 [6.16; 7.13]** ✓ | 7.62 [6.96; 8.27] | 117 [74.9; 159] | <10⁻⁴ (0.92) |
| Tỷ lệ dữ liệu bù đã giao (↑) | **0.955 [0.918; 0.992]** | *0.947 [0.904; 0.990]* | *0.946 [0.900; 0.992]* | 0.446 [0.396; 0.495] | <10⁻⁴ (0.90) |
| Công bằng Jain (↑) | *0.986 [0.971; 1.000]* | **0.986 [0.973; 0.999]** | *0.983 [0.967; 1.000]* | 0.756 [0.695; 0.818] | <10⁻⁴ (0.90) |

* **New-first** cắt 91% [88%; 92%] độ trễ dữ liệu mới (p95 = 0.107 s ≈ 1 tick ΔT), nhưng đổi lại độ trễ dữ liệu bù gấp 9.5× theo tỷ số từng seed (181 s vs 22 s), đỉnh tồn đọng gấp ~3×, và chỉ giao được 45% dữ liệu bù (hạn mức `q = 0.05·C` quá nhỏ).
* **FIFO, RR, RL** đều giao ~95% dữ liệu bù với đỉnh ~16.000 đơn vị; RR và RL giảm một nửa độ trễ dữ liệu mới (−49% và −53%) với cái giá +12–13% độ trễ bù, còn RR xả tồn đọng nhanh nhất (6.65 s, −9% so với FIFO).

### 7.4 So sánh từng cặp với FIFO trên mọi kịch bản

![Tỷ số so với FIFO, khoảng tin cậy 95%](../analysis/figures/stats_forest_vs_fifo.png)

**Độ trễ dữ liệu mới, trung bình & p95 (tỷ số so với FIFO)**

| kịch bản | TB: RR / FIFO | TB: RL / FIFO | TB: NF / FIFO | p95: RR / FIFO | p95: RL / FIFO | p95: NF / FIFO |
|---|---|---|---|---|---|---|
| `base` | -49% [-54%; -44%] | -53% [-56%; -49%] | -91% [-92%; -88%] | -78% [-85%; -67%] | -58% [-62%; -54%] | -97% [-98%; -97%] |
| `N4` | -42% [-46%; -39%] | -48% [-52%; -45%] | -91% [-93%; -89%] | -55% [-70%; -31%] | -51% [-54%; -48%] | -98% [-98%; -97%] |
| `N10` | -63% [-70%; -54%] | -52% [-57%; -48%] | -87% [-90%; -83%] | -96% [-97%; -94%] | -61% [-66%; -56%] | -96% [-97%; -95%] |
| `N16` | -64% [-65%; -62%] | -50% [-53%; -47%] | -82% [-84%; -80%] | -94% [-95%; -93%] | -63% [-66%; -59%] | -94% [-95%; -93%] |
| `rho0.4` | -48% [-55%; -41%] | -64% [-70%; -57%] | -64% [-70%; -57%] | -85% [-89%; -80%] | -85% [-89%; -81%] | -85% [-89%; -81%] |
| `rho0.9` | -25% [-33%; -17%] | -16% [-18%; -15%] | -97% [-98%; -97%] | +49% [+32%; +69%] | -18% [-20%; -15%] | -99% [-99%; -99%] |
| `rho1.1` | -15% [-19%; -10%] | +6.1% [+4.7%; +7.5%] | -85% [-89%; -79%] | +58% [+41%; +76%] | +12% [+8.4%; +15%] | -79% [-85%; -72%] |
| `imbalance_zipf` | -33% [-38%; -27%] | -50% [-54%; -47%] | -92% [-94%; -90%] | -33% [-48%; -15%] | -56% [-61%; -50%] | -98% [-98%; -97%] |
| `imbalance_dominant` | -13% [-23%; -2.1%] | -43% [-48%; -39%] | -94% [-96%; -92%] | +3.8% [-11%; +21%] (ns) | -47% [-50%; -43%] | -98% [-99%; -98%] |
| `storm` | -36% [-38%; -34%] | -43% [-44%; -42%] | -87% [-88%; -86%] | -66% [-79%; -45%] | -46% [-47%; -44%] | -97% [-97%; -97%] |

**Độ trễ dữ liệu bù TB & Thời gian xả tồn đọng (tỷ số so với FIFO)**

| kịch bản | Bù TB: RR / FIFO | Bù TB: RL / FIFO | Bù TB: NF / FIFO | Xả: RR / FIFO | Xả: RL / FIFO | Xả: NF / FIFO |
|---|---|---|---|---|---|---|
| `base` | +12% [+6.9%; +16%] | +13% [+8.9%; +18%] | +850% [+646%; +1110%] | -9.0% [-12%; -5.9%] | +3.8% [+1.3%; +6.3%] | +1158% [+781%; +1696%] |
| `N4` | +13% [+12%; +15%] | +17% [+15%; +19%] | +1038% [+890%; +1208%] | -3.7% [-6.7%; -0.5%] | +1.8% [+0.7%; +2.9%] | +866% [+482%; +1503%] |
| `N10` | +11% [+9.7%; +12%] | +9.9% [+8.3%; +12%] | +891% [+713%; +1108%] | -11% [-15%; -8.0%] | +2.6% [+0.2%; +5.0%] | +2426% [+1891%; +3104%] |
| `N16` | +4.8% [-1.6%; +11%] ⁽ʷ⁾ | +5.9% [+4.4%; +7.5%] | +816% [+638%; +1036%] | -15% [-19%; -11%] | +0.6% [-0.8%; +2.0%] (ns) | +2759% [+2184%; +3478%] |
| `rho0.4` | +2.8% [+2.4%; +3.1%] | +8.0% [+7.2%; +8.8%] | +489% [+354%; +665%] | -3.4% [-5.6%; -1.2%] | +37% [+30%; +46%] | +3155% [+2567%; +3873%] |
| `rho0.9` | +33% [+22%; +45%] | +15% [+10.0%; +21%] | +934% [+730%; +1188%] | -16% [-22%; -8.9%] | +0.5% [-1.0%; +2.0%] (ns) | +275% [+160%; +442%] |
| `rho1.1` | +40% [+21%; +62%] | -35% [-41%; -29%] | +477% [+403%; +562%] | +86% [-15%; +310%] (ns) | +6.6% [-5.6%; +20%] (ns) | +323% [+60%; +1016%] ⁽ʷ⁾ |
| `imbalance_zipf` | +11% [+7.2%; +15%] | +16% [+11%; +22%] | +948% [+754%; +1185%] | -17% [-24%; -9.1%] | +4.0% [+1.9%; +6.0%] | +1100% [+767%; +1561%] |
| `imbalance_dominant` | +11% [+8.5%; +14%] | +23% [+18%; +27%] | +869% [+693%; +1085%] | -28% [-35%; -21%] | +4.0% [-0.3%; +8.5%] ⁽ʷ⁾ | +927% [+663%; +1282%] |
| `storm` | +18% [+17%; +19%] | +23% [+22%; +24%] | +784% [+749%; +821%] | -20% [-23%; -18%] | +1.4% [+0.6%; +2.3%] | +749% [+702%; +798%] |

**Đỉnh tồn đọng & Tỷ lệ dữ liệu bù đã giao (tỷ số so với FIFO)**

| kịch bản | Đỉnh: RR / FIFO | Đỉnh: RL / FIFO | Đỉnh: NF / FIFO | Giao: RR / FIFO | Giao: RL / FIFO | Giao: NF / FIFO |
|---|---|---|---|---|---|---|
| `base` | +1.2% [-1.0%; +3.4%] (ns) | +0.6% [-0.7%; +1.9%] (ns) | +208% [+158%; +268%] | -1.0% [-2.5%; +0.5%] (ns) | -1.2% [-3.2%; +0.9%] (ns) | -54% [-58%; -50%] |
| `N4` | -0.4% [-1.2%; +0.4%] (ns) | +0.0% [-0.3%; +0.3%] (ns) | +204% [+153%; +265%] | -0.4% [-1.0%; +0.1%] (ns) | -0.5% [-1.2%; +0.1%] (ns) | -52% [-58%; -45%] |
| `N10` | -0.0% [-0.4%; +0.3%] (ns) | +0.0% [-0.3%; +0.4%] (ns) | +325% [+264%; +397%] | -1.0% [-2.8%; +0.9%] (ns) | -0.8% [-2.2%; +0.7%] (ns) | -54% [-58%; -50%] |
| `N16` | -0.5% [-1.2%; +0.2%] (ns) | -0.2% [-0.9%; +0.4%] (ns) | +435% [+350%; +536%] | -1.3% [-3.3%; +0.7%] ⁽ʷ⁾ | -1.3% [-3.2%; +0.7%] ⁽ʷ⁾ | -55% [-58%; -53%] |
| `rho0.4` | +0.1% [-0.2%; +0.5%] (ns) | +0.3% [-0.3%; +0.9%] (ns) | +93% [+67%; +123%] | -0.5% [-1.5%; +0.5%] (ns) | -1.3% [-3.9%; +1.3%] (ns) | -28% [-33%; -21%] |
| `rho0.9` | +4.8% [-0.2%; +10%] (ns) | +1.0% [-0.8%; +2.9%] (ns) | +256% [+202%; +318%] | -1.5% [-3.1%; +0.0%] ⁽ʷ⁾ | -1.0% [-2.7%; +0.7%] (ns) | -64% [-67%; -60%] |
| `rho1.1` | +1.9% [+0.4%; +3.4%] | +0.1% [-0.1%; +0.4%] (ns) | +27% [+19%; +36%] | -4.1% [-7.2%; -1.1%] | +7.3% [+3.7%; +11%] | -68% [-71%; -64%] |
| `imbalance_zipf` | +1.6% [-1.2%; +4.5%] (ns) | +0.6% [-1.4%; +2.6%] (ns) | +208% [+165%; +259%] | -1.0% [-2.0%; +0.0%] (ns) | -1.6% [-3.4%; +0.3%] (ns) | -56% [-61%; -51%] |
| `imbalance_dominant` | +3.6% [-0.3%; +7.8%] (ns) | +1.0% [-0.6%; +2.7%] (ns) | +139% [+105%; +177%] | -0.6% [-1.3%; +0.0%] (ns) | -1.8% [-3.6%; -0.1%] (ns) | -55% [-61%; -48%] |
| `storm` | +0.0% [+0.0%; +0.0%] (ns) | +0.0% [+0.0%; +0.0%] (ns) | +56% [+50%; +62%] | +0.0% [+0.0%; +0.0%] (ns) | +0.0% [+0.0%; +0.0%] (ns) | -27% [-28%; -26%] |

### 7.5 Trục số lượng biên `N` (`N = 4, 6, 10, 16`, giữ `ρ = 0.7`)

![Quét theo N](../analysis/figures/stats_sweep_N.png)

* Khi `N` tăng với tổng tải cố định, tải mỗi biên `λ_i = ρ·C/N` giảm ⇒ mỗi đợt mất kết nối tích ít tồn đọng hơn: đỉnh tồn đọng giảm 28% từ `N=6` lên `N=10`; độ trễ dữ liệu mới của FIFO, RR, RL giảm 26–47% ở mỗi bước từ 6→10 và 10→16.
* Độ trễ dữ liệu bù và tỷ lệ giao hầu như không đổi có ý nghĩa theo `N` (vì phần lớn độ trễ bù là thời gian nằm chờ trong lúc đường truyền bị ngắt). Ở `N=16`, khác biệt độ trễ bù giữa FIFO, RR và RL nhỏ tới mức không phân biệt được; các chỉ số của New-first gần như bất biến theo `N`.

### 7.6 Trục tải `ρ`, kể cả quá tải (`ρ = 0.4, 0.7, 0.9, 1.1`)

![Quét theo ρ](../analysis/figures/stats_sweep_rho.png)

* Độ trễ dữ liệu mới của FIFO, RR, RL tăng 4–7× ở mỗi bước `0.4 → 0.7 → 0.9` và tăng 10–13× khi sang `ρ = 1.1`. New-first giữ gần phẳng đến `ρ = 0.9` (`+0.8%`, `+3.2%`), chỉ tăng lên `6.04 s` khi quá tải; tỷ lệ giao dữ liệu bù của nó giảm đều (`71%` ở `0.4` → `45%` ở `0.7` → `35%` ở `0.9` → `29%` ở `1.1`).
* **Điểm đảo chiều tại quá tải (`rho1.1`):**

| chỉ số (`rho1.1`) | FIFO | Round-robin | Rate-limit | New-first | Friedman p (W) |
|---|---|---|---|---|---|
| Độ trễ dữ liệu mới, TB (s, ↓) | 30.9 [28.3; 33.5] | 26.5 [23.9; 29.1] | 32.8 [30.1; 35.6] | **6.04 [3.32; 8.76]** ✓ | <10⁻⁴ (0.94) |
| Độ trễ dữ liệu mới, p95 (s, ↓) | 56.3 [51.7; 60.9] | 88.6 [80.2; 97.0] | 62.7 [57.6; 67.9] | **14.2 [9.20; 19.2]** ✓ | <10⁻⁴ (0.96) |
| Độ trễ dữ liệu bù, TB (s, ↓) | 39.5 [32.7; 46.4] | 53.8 [49.7; 57.9] | **26.8 [20.4; 33.2]** ✓ | 223 [204; 241] | <10⁻⁴ (0.94) |
| Độ trễ dữ liệu bù, p95 (s, ↓) | 81.3 [48.7; 114] | 118 [103; 133] | **72.3 [37.0; 108]** ✓ | 417 [381; 454] | <10⁻⁴ (0.86) |
| Đỉnh tồn đọng (đơn vị, ↓) | **81 177 [77 642; 84 712]** | 82 862 [78 301; 87 422] | *81 289 [77 692; 84 886]* | 104 956 [94 355; 115 556] | <10⁻⁴ (0.71) |
| Thời gian xả tồn đọng, TB (s, ↓) | **38.4 [17.6; 59.3]** | *66.9 [48.1; 85.7]* | *39.0 [18.7; 59.3]* | *125 [78.4; 172]* | 0.0006 (0.65) |
| Tỷ lệ dữ liệu bù đã giao (↑) | 0.875 [0.835; 0.914] | 0.841 [0.793; 0.890] | **0.940 [0.891; 0.990]** ✓ | 0.288 [0.253; 0.323] | <10⁻⁴ (0.92) |
| Công bằng Jain (↑) | *0.972 [0.957; 0.988]* | 0.966 [0.949; 0.983] | **0.982 [0.963; 1.000]** | 0.676 [0.605; 0.747] | <10⁻⁴ (0.83) |

Khi quá tải (`ρ = 1.1`), **Rate-limit** vươn lên tốt nhất cho dữ liệu bù (`26.8 s`, −35% so với FIFO; giao `94.0%` vs `87.5%` của FIFO) nhờ giữ cố định băng thông `R = 0.5·C`, chỉ tăng `+9%` độ trễ bù từ `0.9 → 1.1` trong khi FIFO và RR tăng gấp đôi (`+95%`, `+105%`).

### 7.7 Chênh lệch tồn đọng (`imbalance_zipf`, `imbalance_dominant`)

* Thứ hạng tổng thể giữ nguyên: New-first nhanh nhất cho dữ liệu mới, FIFO nhanh nhất cho dữ liệu bù (✓ ở cả hai kịch bản), RR xả nhanh nhất (`−28%` ở `imbalance_dominant`, mức cao nhất mọi kịch bản).
* **Round-robin mất phần lớn ưu thế dữ liệu mới khi tải dồn một biên:** ở `imbalance_dominant`, độ trễ dữ liệu mới TB của RR chỉ còn tốt hơn FIFO `13%` (so với `49%` ở `base`), còn p95 không khác FIFO (`+3.8%`, ns), trong khi Rate-limit giữ nguyên lợi thế (`−43%` TB, `−47%` p95).

### 7.8 Tái kết nối đồng loạt (`storm`) so với rải rác (`base`)

| chỉ số (`storm`) | FIFO | Round-robin | Rate-limit | New-first | Friedman p (W) |
|---|---|---|---|---|---|
| Độ trễ dữ liệu mới, TB (s, ↓) | 0.557 [0.522; 0.592] | 0.359 [0.331; 0.387] | 0.317 [0.298; 0.336] | **0.072 [0.071; 0.072]** ✓ | <10⁻⁴ (0.98) |
| Độ trễ dữ liệu mới, p95 (s, ↓) | 3.81 [3.58; 4.04] | 1.83 [1.35; 2.30] | 2.08 [1.95; 2.21] | **0.107 [0.106; 0.107]** ✓ | <10⁻⁴ (0.90) |
| Độ trễ dữ liệu bù, TB (s, ↓) | **12.0 [11.8; 12.3]** ✓ | 14.2 [14.0; 14.5] | 14.8 [14.5; 15.1] | 107 [102; 112] | <10⁻⁴ (1.00) |
| Độ trễ dữ liệu bù, p95 (s, ↓) | **20.7 [20.3; 21.1]** ✓ | 21.7 [21.2; 22.2] | 21.1 [20.7; 21.5] | 168 [161; 176] | <10⁻⁴ (1.00) |
| Đỉnh tồn đọng (đơn vị, ↓) | **8 556 [8 245; 8 867]** | *8 556 [8 245; 8 867]* | *8 556 [8 245; 8 867]* | 13 383 [12 720; 14 046] | <10⁻⁴ (1.00) |
| Thời gian xả tồn đọng, TB (s, ↓) | 17.5 [16.6; 18.3] | **13.9 [13.1; 14.8]** ✓ | 17.7 [16.8; 18.6] | 148 [140; 157] | <10⁻⁴ (1.00) |
| Tỷ lệ dữ liệu bù đã giao (↑) | **1.00 [1.00; 1.00]** | *1.00 [1.00; 1.00]* | *1.00 [1.00; 1.00]* | 0.729 [0.716; 0.741] | <10⁻⁴ (1.00) |
| Công bằng Jain (↑) | **1.00 [1.00; 1.00]** | *1.00 [1.00; 1.00]* | *1.00 [1.00; 1.00]* | 0.906 [0.877; 0.936] | <10⁻⁴ (1.00) |

FIFO, RR và RL đều xả hết tồn đọng mọi storm (`1.00` ở cả 20/20 seed) và có đỉnh tồn đọng giống hệt nhau (`8 556`). FIFO hơn hẳn ở độ trễ bù (`12.0 s`; RR `+18%`, RL `+23%`); RL tốt nhất cho dữ liệu mới trong nhóm phục vụ bù (`−43%` vs FIFO); RR xả mỗi đợt nhanh nhất (`−20%`). New-first giao `73%` dữ liệu bù (do tổng dữ liệu bù ở storms-only ít hơn: `41 900` vs `80 800` ở `base`), nhưng độ trễ bù vẫn gấp `8.8×` FIFO.

### 7.9 Công bằng giữa các biên (`jainBackfill`) & Độ tin cậy thống kê

* **Jain fairness:** FIFO, RR và RL đạt từ `0.966` trở lên ở cả 10 kịch bản (chênh nhau `< 1%`, chủ yếu ns). New-first tụt rõ rệt: từ `0.676` (`rho1.1`) đến `0.906` (`storm`). Với các chính sách phục vụ hết tồn đọng trước khi hết giờ, tỷ lệ hoàn thành tiến tới `1` nên công bằng về *độ trễ* mới là trục phân biệt thực chất.
* **Độ tin cậy trên 480 so sánh cặp của grid chính:** **375/480** có ý nghĩa theo paired t-test hiệu chỉnh Holm (và **377/480** theo FDR Benjamini–Hochberg); **16/480** cặp bất đồng giữa t-test và Wilcoxon (không tính là khác biệt vững, chủ yếu ở các cặp FIFO/RR/RL sát 1 như `N16`). Shapiro–Wilk bác bỏ tính chuẩn ở `237/471` so sánh (nên yêu cầu kép cả Wilcoxon là cần thiết). Kỹ thuật CRN giảm phương sai trung vị **2.5×** (IQR `1.1–24.1×`).

### 7.10 Tái kết nối đồng loạt ở các mức tải khác (tổ hợp `storm × ρ`)

Ba ô bổ sung `storm_rho0.4`, `storm_rho0.9`, `storm_rho1.1` (20 lần lặp mỗi ô = 240 lần chạy mới trong `results/crossing/`, chế độ storms-only) được đặt cạnh các ô rải rác cùng mức tải:

| chỉ số | mất kết nối | ρ = 0.4 | ρ = 0.7 | ρ = 0.9 | ρ = 1.1 |
|---|---|---|---|---|---|
| Độ trễ dữ liệu mới, TB | rải rác / storm | NF = RL / NF ✓ | NF ✓ / NF ✓ | NF ✓ / NF ✓ | NF ✓ / NF ✓ |
| Độ trễ dữ liệu bù, TB | rải rác / storm | FIFO ✓ / FIFO ✓ | FIFO ✓ / FIFO ✓ | FIFO ✓ / FIFO ✓ | RL ✓ / RL ✓ |
| Đỉnh tồn đọng | rải rác / storm | FIFO = RR = RL | FIFO = RR = RL | FIFO = RR = RL | FIFO=RL / NF=FIFO=RL=RR |
| Thời gian xả, TB | rải rác / storm | RR ✓ / RR ✓ | RR ✓ / RR ✓ | RR ✓ / RR ✓ | đồng hạng / RR ⁽*⁾ |
| Tỷ lệ bù đã giao | rải rác / storm | FIFO = RR = RL | FIFO = RR = RL | FIFO = RR = RL | RL ✓ / RL ✓ |

⁽*⁾ Ở `storm_rho1.1`, chỉ RR hoàn tất được các lần xả trong cửa sổ đo (`233 [169; 297] s`, `n = 10/20` seed), vì FIFO/RL/NF không làm cạn được cả hai hàng đợi trước khi hết giờ khi quá tải.

![Storm (nét liền) và rải rác (nét đứt) ở bốn mức tải](../analysis/figures/crossing_rho.png)
![Tồn đọng dữ liệu bù dưới storm, ρ = 0.9 và 1.1, seed 0](../analysis/figures/crossing_ticks.png)

* **Ở `ρ ≤ 0.9`**, mọi kết luận của `storm` (`ρ = 0.7`) bảo toàn hoàn toàn: NF nhanh nhất cho dữ liệu mới, FIFO nhanh nhất cho dữ liệu bù (✓), RR xả nhanh nhất (✓), và cả ba chính sách FIFO/RR/RL giao `100%` dữ liệu bù. Tại `ρ = 0.9`, RR có p95 dữ liệu mới tệ hơn FIFO (`+76%`, và `+43%` ở `1.1`), còn RL vẫn thấp hơn FIFO `12%` ở `0.9`.
* **Ở `storm_rho1.1` (quá tải dưới storm):** Rate-limit vượt trội hơn nữa — độ trễ bù chỉ `18.6 s` so với `32.0 s` của FIFO (`−42% [−43%; −41%]`) và `48.9 s` của RR, đồng thời là **chính sách duy nhất giao hết 100% dữ liệu bù** (FIFO `0.80`, RR `0.83`, NF `0.47`). Ngược lại, New-first có độ trễ dữ liệu mới lên `19.4 s` (gấp `4.3×` khi rải rác) vì trong `storms-only` các biên kết nối phần lớn thời gian nên riêng dữ liệu mới đã chiếm `1.01·C`.
* **So sánh storm vs rải rác ở cùng mức tải:** Storms-only có đúng 15 lần mất kết nối (so với trung bình 32 khi rải rác), nên đỉnh tồn đọng thấp hơn 40–44% và độ trễ bù thấp hơn 26–35% khi `ρ ≤ 0.9`, nhưng **thời gian xả kéo dài +66% (`ρ=0.4`) → +140% (`0.7`) → +197% (`0.9`)** do 3 biên phải chia nhau phần băng thông dư `(1 − ρ)·C`. Trong 138/144 cặp kiểm định được ở 3 ô mới, 111 cặp có ý nghĩa ở cả hai kiểm định và không cặp nào bất đồng.

### 7.11 Chọn chính sách theo điều kiện & Giới hạn

| Điều kiện / Mục tiêu | Nên chọn | Căn cứ thực nghiệm (20 lần lặp, so với FIFO cùng seed) |
|---|---|---|
| Dữ liệu mới phải đến ngay (cảnh báo, thời gian thực), dữ liệu bù chờ được | **New-first** | Độ trễ dữ liệu mới thấp nhất 10/10 kịch bản (−64% đến −97%), nhưng độ trễ bù gấp 5.8–11× và chỉ giao 29–73% |
| Dữ liệu bù phải về sớm và đủ (đối soát, tính cước, lưu trữ) | **FIFO** | Độ trễ bù thấp nhất và hơn hẳn ở 8/10 kịch bản; tỷ lệ giao cao nhất hoặc ngang cao nhất ở 9/10 |
| Cân bằng hai loại dữ liệu khi tải vừa (`ρ ≤ 0.7`) và chia đều giữa các biên | **Round-robin** | Giảm độ trễ dữ liệu mới 42–64%, độ trễ bù chỉ +3% đến +13%; xả tồn đọng nhanh nhất ở 9/10 kịch bản |
| Tải cao (`ρ ≈ 0.9`) hoặc tải dồn một biên | **Rate-limit** | Giữ tốt đuôi p95 dữ liệu mới: −18% (`rho0.9`), −47% (`imbalance_dominant`), −12% (`storm_rho0.9`), trong khi RR tệ đi rõ rệt |
| Quá tải (`ρ > 1`) | **Rate-limit** (cho bù) / **New-first** (cho mới) | RL: độ trễ bù −35% (`rho1.1`), −42% và giao 100% (`storm_rho1.1`). NF: dữ liệu mới 6.0 s (rải rác) / 19.4 s (storm) |
| Nhiều biên tái kết nối đồng loạt (`COHORT`) | **FIFO** (`ρ ≤ 0.9`), **Rate-limit** (`ρ > 1` hoặc cần mới nhanh) | `ρ ≤ 0.9`: FIFO ✓ độ trễ bù, FIFO/RR/RL giao hết; RL giảm dữ liệu mới 13–44%. `ρ=1.1`: RL ✓ và giao 100%; tránh NF |
| Công bằng giữa các biên | FIFO, RR hoặc RL | Jain ≥ 0.966 (chênh < 1%); NF thấp nhất (0.68–0.91) |

> **Khuyến nghị mặc định ít rủi ro nhất:** Nếu chưa biết trước điều kiện vận hành, **Rate-limit (`R = 0.5·C`)** là lựa chọn an toàn nhất: không thua nặng ở chỉ số nào (không quá tải: bù chậm hơn FIFO 6–30% nhưng đỉnh và tỷ lệ giao tương đương), giảm ~50% độ trễ dữ liệu mới khi `ρ ≤ 0.7`, giữ đuôi p95 ổn định ở tải cao/lệch, và dẫn đầu về phục vụ tồn đọng khi quá tải cả dưới rải rác lẫn storm.

**Giới hạn của nghiên cứu:**
1. Thiết kế quét từng yếu tố quanh `base` không đo các tương tác bậc cao chưa thử (ngoài `storm × ρ` đã đo, chưa đo `N × ρ` hay `imbalance × storm`).
2. `rho1.1` là chế độ không có trạng thái dừng (tồn đọng tăng vô hạn theo thời gian), các giá trị tuyệt đối phụ thuộc độ dài cửa sổ `600 s`.
3. `backDelayMean` và `drainMean` chỉ thống kê trên các đơn vị/đợt xả đã hoàn tất trong cửa sổ đo; ở New-first cần đọc song song với `backDelivered`.
4. Kịch bản `storm` trong dữ liệu công bố dùng chế độ mặc định `cohortStormsOnly = true`; chế độ pha trộn `cohortStormsOnly = false` đã được cài đặt và kiểm chứng ở cả Java lẫn Web nhưng chưa quét thống kê 20 lần lặp.
5. Các con số định lượng của Rate-limit và New-first gắn với `R = 0.5·C` và `q = 0.05·C`.
6. Với 20 lần lặp, các cặp FIFO/RR/RL có tỷ số gần 1 với CI rộng cần diễn giải là "chưa phân biệt được ở cỡ mẫu 20", không phải "bằng nhau tuyệt đối".

---

## 8. Hướng dẫn chạy, tái lập và kịch bản demo

Mọi lệnh Windows chạy từ **thư mục gốc repo** (`ifogsim2-backlog-policies/`). Bản Linux/macOS dùng `sim/build.sh`, `sim/run.sh`, `sim/demo.sh`.

### 8.1 Kiểm tra môi trường & Build

```powershell
java -version                                       # JDK 21+ (Eclipse Temurin 21, OpenJDK 21...)
python --version                                    # Python 3 + numpy, scipy, matplotlib
node --version                                      # Node.js (tùy chọn để chạy test web headless)

.\sim\build.ps1                                     # -> "[build] OK -> ...\sim\build\classes"
```
*(Lưu ý PowerShell 5.1: gọi trực tiếp `.\sim\build.ps1`, không chuyển hướng `2>&1` hay `*>` trực tiếp trong shell vì thông báo `Note:` của `javac` có thể bị coi là lỗi.)*

### 8.2 Chạy mô phỏng, tự kiểm chứng và tái lập toàn bộ số liệu

```powershell
# 1) Tự kiểm chứng khung mô phỏng (mặc định ~1 phút; dùng "fast" hoặc "full" khi gọi trực tiếp Java)
.\sim\run.ps1 test

# 2) Chạy đơn lẻ một kịch bản/chính sách/seed -> results/runs/<scenario>/
.\sim\run.ps1 run -Policy fifo -Scenario base -Seed 0

# 3) Tái lập toàn bộ 200 lần chạy chính (seed 0-4, có tick CSV)
.\sim\run.ps1 grid -Seeds 5

# 4) Tái lập 600 lần chạy bổ sung (seed 5-19, 2 JVM song song; rho1.1 cần -Xmx2g đã đặt sẵn)
.\sim\run.ps1 grid -FirstSeed 5 -Seeds 15 -Jobs 2 -NoTicks -OutDir results/replications

# 5) Tái lập 240 lần chạy tổ hợp storm x rho
.\sim\run.ps1 grid -Scenario crossing -Seeds 1 -OutDir results/crossing
.\sim\run.ps1 grid -Scenario crossing -FirstSeed 1 -Seeds 19 -Jobs 2 -NoTicks -OutDir results/crossing

# 6) Chạy lại các script thống kê và bảng/đồ thị
pip install -r analysis/requirements.txt
python analysis/stats.py --no-figures               # bỏ --no-figures nếu muốn vẽ lại ảnh PNG
python analysis/crossing.py
python analysis/analyze.py                          # bảng tóm tắt 5 seed đầu -> analysis/tables.md
```

### 8.3 Demo nhanh cho buổi trình bày

```powershell
.\sim\demo.ps1                                      # in kết luận thống kê từ 800 lần chạy đã commit
.\sim\demo.ps1 -Mode quick -Scenario storm          # chạy trực tiếp 4 chính sách × 10 seed rồi phân tích
.\sim\demo.ps1 -Mode web                            # mở web/index.html trên trình duyệt
```

**Gợi ý kịch bản demo trên trình duyệt (`web/index.html`, 5–7 phút):**
1. **FIFO vs Rate-limit (`N=6, ρ=0.7, EVEN, SCATTERED`):** quan sát lúc có tồn đọng lớn phục hồi — FIFO để dữ liệu mới xếp sau tồn đọng; chuyển sang `ratelimit` thấy dải cam phẳng `60/tick` giữ cho dữ liệu mới lưu thông.
2. **Bỏ đói tồn đọng (`newfirst`):** thanh tồn đọng cam leo tuyến tính suốt cả lượt chạy (dải cam chỉ `6/tick`) trong khi độ trễ dữ liệu mới phẳng gần 0.
3. **Bão tái kết nối (`COHORT`):** chọn `storms-only` thấy ~50% LED chuyển đỏ đồng loạt ở các mốc 120 s, 240 s; bật thử `storms + post-storm scattered` (`delay = 90 s`) thấy các đợt đứt rải rác xuất hiện trở lại sau storm.
4. **Quá tải (`ρ = 1.1`):** bấm **Run 4 policies (same seed)** trong card *Batch compare* để chứng minh trực tiếp Rate-limit cho độ trễ dữ liệu bù thấp nhất và sản lượng bù cao nhất.

---

## 9. Phụ lục: Lịch sử rà soát độc lập 15 phát hiện lỗi

Một đợt rà soát kỹ thuật độc lập đã đối chiếu 15 nhận xét với mã nguồn và số liệu thực tế; các lỗi thực sự đã được sửa hoàn chỉnh và toàn bộ dữ liệu bị ảnh hưởng đã được sinh lại (lưu ý: các con số trích lúc sửa bug ở vòng trước đã được thay bằng số liệu chính thức 20 lần lặp tại Mục 7 và [`analysis/STATS.md`](../analysis/STATS.md)).

| # | Nhóm & Mô tả vấn đề | Kết luận | Hành động đã thực hiện |
|---|---|---|---|
| 1 | `jainBackfill ≡ 1.0` do không tăng `deliveredBackA[]` trong `UnitRegistry.onArrived()` | Xác nhận (lỗi thật) | Sửa ghi nhận `deliveredBackA[u.edgeIndex]++`; chỉ số Jain phản ánh chính xác mức phân biệt `newfirst` |
| 2 | `RoundRobinPolicy` vứt bỏ token dư do `drainEdgeMerged` trả `void` (lãng phí ~43% ngân sách ở `imbalance_dominant`) | Xác nhận (nghiêm trọng hơn báo cáo) | Sửa `drainEdgeMerged` trả về số token thực dùng và chia lại phần dư (cả Java lẫn `web/engine.js`); sinh lại toàn bộ grid |
| 3 | Công thức `jainBackfill()` trên `web/engine.js` loại bỏ biên đói (`x > 0`) | Xác nhận | Đồng bộ công thức tỷ lệ theo biên với Java; giữ biên đói với tỷ lệ 0 |
| 4 | Thiếu bộ nhớ JVM khi `rho1.1` (~633k đối tượng) | Xác nhận | Đặt mặc định `-Xmx2g` trong `run.ps1`, `run.sh`, `ExperimentRunner` (cho phép ghi đè qua `BACKFILL_JVM`) |
| 5 | Chưa assert tổng grant mỗi tick `≤ tokens` | Xác nhận | Thêm kiểm tra sau `allocate()` trong `SchedulerEntity` |
| 6 | Javadoc `AllocationSink` mâu thuẫn với hành vi fail-fast | Xác nhận | Cập nhật Javadoc đúng hợp đồng |
| 7–9 | Quy ước chụp `backlogPeak` sau grant, đếm `outages` trong warmup, ghi đè `drainStart` khi tái đứt | Ghi nhận thiết kế | Giữ nguyên để đồng nhất mọi chính sách; đặc tả tường minh trong Mục 2.4 |
| 10 | Kiểm tra `SelfTest` còn lỏng ở thứ tự so sánh và cận trên năng lực | Xác nhận | So sánh theo chỉ số + khẳng định cùng scenario/seed; siết trần `C·(dataEnd − dataStart) + tokens` |
| 11 | `transmitUnit` thiếu gọi `NetworkUsageMonitor.sendingTuple()` | Xác nhận | Bổ sung lời gọi trong `EdgeServerDevice.transmitUnit` |
| 12 | Javadoc `RunMain` ghi nhầm nhãn tham số thứ 5 | Xác nhận | Sửa Javadoc khớp `runNameOverride` |
| 13–14 | Script chỉ hỗ trợ Windows & cần JDK 21 thủ công | Đúng thực tế | Thêm `sim/build.sh`, `sim/run.sh`, `sim/demo.sh`; ghi rõ yêu cầu JDK 21+ |
| 15 | `LargestBacklogFirst` chỉ là ví dụ mở rộng | Đúng thực tế | Nêu rõ chỉ là ví dụ minh họa, không nằm trong bộ so sánh 4 chính sách |
