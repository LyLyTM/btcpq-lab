# btcpq-lab

Bitcoin chuyển sang chữ ký hậu lượng tử (PQ) thì điều kiện nào thật
sự mâu thuẫn nhau, và phí di chuyển giết output nhỏ ở đâu? Lab này
mô phỏng exact hai bài toán: census toàn bộ chính sách leaf (tập ký
được phép chi) trên các chứng chỉ đường cong/PQ, và kinh tế di
chuyển UTXO trên quần thể tổng hợp — tự trả phí lần chi PQ sau này,
gộp bụi (dust consolidation), chọn output tối ưu dưới ngân sách
vbyte bằng knapsack exact, và replay phí theo ngày. Mọi số là
`Fraction`/số nguyên exact, thư viện chuẩn thuần, không Monte Carlo.

## Nguồn cảm hứng và giới hạn

Paper: Nazmus Salehin Sammo, *Testing Security Conditions for
Bitcoin's Post-Quantum Migration: Spending Paths, Adoption and
Residual Access* (arXiv:2612.38273, nộp 23/12/2026,
https://arxiv.org/abs/2612.38273). Chỉ đọc abstract. Theo abstract:
sáu trạng thái đồng thuận tách điều kiện uỷ quyền khỏi điều kiện
truy cập tiếp tục; chi hybrid có thể lộ khoá đường cong còn mở được
leaf chỉ-đường-cong đang sống, kể cả output kiểu Waystone nếu ví
dùng chung một khoá P-521 cho cả hai đường; trong ngôn ngữ leaf
được liệt kê, không chính sách cố định nào vừa chống phá vỡ đồng
thời các đường cong vừa còn tập ký dùng được sau khi mất chứng chỉ
PQ duy nhất; replay phí 3.393 ngày trên 169,86 triệu output với ngủ
đông 18%, 109 vB/input di chuyển, ngân sách phí 10% cho 45,20%
output gốc di chuyển, output đúng 546 satoshi chiếm 29% quần thể,
ngân sách 25% chạm mốc 80% giá trị/60% output ở ngày 3.244 nhưng
trượt mốc khi đảo ngược chuỗi phí, và tại điểm chạm chỉ 38,252%
output gốc tự trả được lần chi PQ 2.136 vB ở 0,5 sat/vB.

Lab này **không tái lập** mô hình Tamarin, replay phí lịch sử hay
thử nghiệm regtest của paper. Nó tự hình thức hoá: chứng chỉ
`A`,`B` (hai khoá đường cong), `P` (chứng chỉ PQ duy nhất), `Q`
(chứng chỉ PQ/khôi phục thứ hai tuỳ chọn); chính sách là tập các
leaf, leaf là tập chứng chỉ phải cùng ký, ai biết siêu tập của một
leaf thì chi được. Census mọi chính sách trên `{A,B,P}` (128) và
`{A,B,P,Q}` (32.768). Quần thể UTXO tổng hợp 10.000 output hiệu
chuẩn đúng hai số của abstract (29% đúng 546 satoshi, ngủ đông
18%), còn lại là đuôi phải tự đặt — số phần trăm ở đây là của mô
hình này, không phải của chuỗi thật.

## Phát hiện chính (trong mô hình này)

- **Bất khả thi là một đồng nhất thức, không phải giới hạn kỹ
  thuật.** Với chứng chỉ PQ duy nhất, "chống phá vỡ đồng thời hai
  đường cong" và "mất P vẫn chi được" là cùng một điều kiện phủ
  định nhau (kẻ tấn công biết `{A,B}`, chủ mất P cũng còn `{A,B}`):
  đúng **0/128** chính sách thoả cả hai, và từng chính sách đều có
  tính chất này bằng phủ định tính chất kia. Không leaf khéo nào
  thoát được vì hai phía cầm đúng cùng một tập chứng chỉ.
- **Chứng chỉ PQ thứ hai mở cửa — nhưng đối xứng đầy đủ vẫn đóng.**
  Thêm `Q`: 3.840/32.768 chính sách (11,72%) vừa chống phá vỡ hai
  đường cong vừa sống sót khi mất P. Nhưng đòi thêm đối xứng phía
  PQ ("chống phá vỡ cả P lẫn Q" + "mất cả hai khoá đường cong vẫn
  chi được") lại là đồng nhất thức phủ định thứ hai: **0** chính
  sách. Bỏ đúng một điều kiện đối xứng đó thì có 392 chính sách
  thoả mọi yêu cầu còn lại (chống từng chứng chỉ đơn, sống sót mất
  P/mất Q/mất đường cong/mất A), tối thiểu 3 leaf, ví dụ
  `{A,P}|{A,Q}|{P,Q}` — một khoá đường cong cộng một chứng chỉ PQ,
  hoặc cả hai chứng chỉ PQ. Chỉ 16/392 chính sách là antichain
  (không leaf thừa).
- **Chia sẻ khoá giữa hai đường là điểm gãy, không phải hybrid tự
  nó.** Ma trận khả năng 8 chính sách × 8 kịch bản: hybrid OR
  `{A}|{P}` lộ A là mất hết; `{A,B}|{P}` chịu được lộ từng khoá
  riêng nhưng sụp khi cả hai đường cong vỡ; biến thể dùng chung
  khoá `{B}|{P}` sụp ngay khi B lộ — đúng cơ chế abstract cảnh báo
  với khoá P-521 dùng chung. Hybrid AND `{A,P}` và `{A,P}|{B,P}`
  chống mọi kịch bản tấn công trong bảng nhưng chủ mất P là kẹt
  cứng: an toàn tuyệt đối và truy cập tiếp tục vẫn là hai đầu của
  cùng một trục.
- **Sunset đường cong làm kẹt đúng những chính sách từng cứu chủ.**
  Chủ mất P (còn `{A,B}`): 112/128 chính sách chi được trước sunset
  nhờ leaf đường cong, và cả 112 đều kẹt sau sunset khi leaf chứa
  khoá đường cong hết hiệu lực. Phần còn lại 16 chính sách chưa bao
  giờ chi được bằng `{A,B}` ngay từ đầu.
- **Tự trả phí lần chi PQ: đếm output và đếm giá trị kể hai câu
  chuyện ngược nhau.** Lần chi PQ 2.136 vB ở 0,5 sat/vB (phí 1.068
  sat, còn phải chừa output không-bụi 546): chỉ 49% output tự trả
  được nhưng đó là 99,85% giá trị; ở 1 sat/vB còn 35% output/99,71%
  giá trị, ở 5 sat/vB còn 23%/99,42%. Riêng bụi 546 satoshi là 29%
  số output nhưng 0,06% giá trị — mọi mốc "% output di chuyển" bị
  chi phối bởi lớp gần như không có giá trị này.
- **Gộp bụi có vách đá phí chính xác.** Gộp k input 546 sat (109
  vB/input) thành một output không-bụi: phí 0,5–2 sat/vB chỉ cần
  k=2 (ở 2 sat/vB còn đúng 550 sat, sát ngưỡng), 4 sat/vB cần k=7,
  4,9 cần k=68, 5,0 cần k=811, 5,009 cần k=42.710, và từ đúng
  546/109 ≈ 5,0092 sat/vB trở lên thì không k nào cứu được vì biên
  mỗi input ≤ 0. Gần vách, số input cần thiết nổ theo kiểu
  hyperbol chứ không tăng dần.
- **Dưới ngân sách vbyte, thứ tự chọn quan trọng hơn ngân sách.**
  Knapsack exact (6 loại output khác vbyte) ở ngân sách 50.000 vB:
  tối ưu giá trị 9.162.500 sat/459 output, tối ưu số lượng 877
  output nhưng chỉ 2.192.500 sat. Greedy theo mật độ giá trị/vbyte
  chạm đúng tối ưu ở cả ba ngân sách thử (10k/50k/200k vB), trong
  khi "cá voi trước" (giá trị lớn nhất trước) chỉ đạt 2.460.000 —
  dưới một phần ba tối ưu — vì output PQ 2.136 vB ngốn ngân sách.
  Mục tiêu "% output" và "% giá trị" chọn hai tập gần như rời nhau.
- **Đảo ngược chuỗi phí đổi kết quả dù cùng một tập ngày phí.**
  Replay 30 ngày (phí 0,5→15 sat/vB, ngân sách 20.000 vB/ngày, chủ
  chỉ di chuyển khi phí ≤10% giá trị output): phí tăng dần +
  lớn-trước di chuyển 2.013 output (20,13%) tốn 658.251 sat phí;
  cùng 30 ngày đảo ngược di chuyển 3.602 output (36,02%) nhưng tốn
  3.175.388 sat — gấp 4,8 lần phí. Nhỏ-trước ở chuỗi tăng dần cũng
  đạt 3.602 output với 2.031.215 sat. Giá trị di chuyển gần như
  không đổi (~81,6–81,8%, trần do ngủ đông 18%): thứ tự phí và thứ
  tự chọn gần như chỉ quyết định *số output nhỏ* và *tổng phí*,
  không quyết định giá trị.
- **Ngưỡng sẵn lòng trả phí là trần cứng cho số output.** Ngay cả
  ngân sách 100.000 vB/ngày, nhỏ-trước chuỗi tăng dần chỉ di chuyển
  5.755/8.200 output đang hoạt động (57,55% tổng): output nhỏ chỉ
  chịu di chuyển ở ngày phí rẻ nhất mà ngân sách ngày đó có hạn.
  Nới ngưỡng sẵn lòng từ 10% lên 100% giá trị (nhỏ-trước, 20.000
  vB/ngày) tăng số output 3.602→5.490 nhưng *giảm* giá trị di
  chuyển 81,81%→50,00% vì ngân sách bị bụi ăn hết trước khi tới
  lượt output lớn ở ngày phí cao.

## Chạy

```bash
python3 -m unittest discover -s tests -v   # 16 test
python3 benchmarks/bench.py                # 10 bảng, ~20 giây
```

## English summary

Exact toy models of Bitcoin post-quantum migration, inspired by
arXiv:2612.38273 (abstract only; no reproduction of its Tamarin
models, fee replay, or regtest experiments). A census of all leaf
policies over curve/PQ credentials shows the headline impossibility
is an identity: with a sole PQ credential, resisting a joint curve
break and surviving loss of that credential are negations of each
other (0/128 policies); a second PQ credential opens 3,840/32,768
policies, but full PQ-side symmetry closes again (0), and dropping
exactly that one condition leaves 392 policies, minimum 3 leaves
(e.g. `{A,P}|{A,Q}|{P,Q}`). On a synthetic UTXO population (29%
exactly-546-sat outputs, 18% dormancy), only 49% of outputs but
99.85% of value can self-fund a 2,136-vB PQ spend at 0.5 sat/vB;
dust consolidation has an exact fee cliff at 546/109 sat/vB
(k=2 inputs at 2 sat/vB, k=811 at 5, impossible above the cliff);
value-density greedy matches the exact knapsack optimum while
largest-first reaches under a third of it; and reversing the same
30 fee days moves 3,602 vs 2,013 outputs at 4.8x the fees, with
moved value nearly unchanged. Standard library only, exact
`Fraction` arithmetic, 16 tests, 10 benchmark tables.

## Giấy phép

MIT — xem `LICENSE`.
