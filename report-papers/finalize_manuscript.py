"""Fill the manuscript from reviewer CSVs, preserving native Word math and styles.

Run with the bundled document Python after reviewer_tables.py and the plot script.
The first source copy is retained under report_exports/docx_review/.
"""
from pathlib import Path
import csv
import json
import shutil
from copy import deepcopy
from docx import Document
from docx.oxml.ns import qn
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'report_exports/docx_review'
TARGET=ROOT/'report-papers/main_chinh_sua_SIEV-2026-051.docx'
SOURCE=WORK/'original.docx'
WORK.mkdir(parents=True,exist_ok=True)
if not SOURCE.exists(): shutil.copy2(TARGET,SOURCE)
d=Document(SOURCE)
original_math=[etree.tostring(m) for m in d.element.xpath('//m:oMath')]
def read(n): return list(csv.DictReader((ROOT/'report_exports/reviewer_tables'/n).open()))
t1=read('T1_absolute_means.csv');t2=read('T2_paired_effects.csv');t3=read('T3_common_served.csv');t4=read('T4_break_even.csv')
scenarios=['normal','peak','high_demand']
def num(x,n=3,sign=False):
    v=float(x);return (f'{v:+.{n}f}' if sign else f'{v:.{n}f}').replace('-', '−').replace('.',',')
def effect(r,n=3): return f"{num(r['mean'],n,True)} [{num(r['ci_low'],n)}; {num(r['ci_high'],n)}]"
def get(rows,s,c=None,m=None):
    return next(r for r in rows if r['scenario']==s and (c is None or r.get('comparator',r.get('policy'))==c) and (m is None or r['metric']==m))
def text(p,value):
    # Keep paragraph properties and the existing font/size. Preserve bold lead-ins.
    rr=p.runs
    if not rr: p.add_run(value);return
    if len(rr)>1 and rr[0].bold and value.startswith(rr[0].text):
        prefix=rr[0].text;rr[1].text=value[len(prefix):]
        for r in rr[2:]:r.text=''
    else:
        rr[0].text=value
        for r in rr[1:]:r.text=''
    for r in p.runs:r.font.highlight_color=None
def p(i,value): text(d.paragraphs[i],value)
def cell(t,r,c,value):text(d.tables[t].cell(r,c).paragraphs[0],value)

# Table 5: unpaired absolute means and sample SDs, in the source units.
metrics=['avg_response_time_min','feasible_rate_overall','SLA_pass_rate','time_to_compatible_hospital']
for i,s in enumerate(scenarios):
    for j,c in enumerate(['B0','B3','B4','B6']):
        r=get(t1,s,c)
        assert int(r['n'])==30
        for k,m in enumerate(metrics):cell(4,1+i*4+j,2+k,f"{num(r[m+'_mean'],2)} ± {num(r[m+'_sd'],2)}")

# Tables 6 and 8: the definition is B6 minus comparator, never oriented improvement.
for i,s in enumerate(scenarios):
    for j,c in enumerate(['B3','B4']):
        row=1+i*2+j
        a=get(t2,s,c,'avg_response_time_min');b=get(t2,s,c,'feasible_rate_overall');shared=get(t3,s,c)
        assert float(a['mean'])>0 and float(shared['ci_low'])>0 and int(shared['n'])==30
        for col,r,n in [(2,a,3),(4,b,2)]:
            cell(5,row,col,effect(r,n));cell(5,row,col+1,num(r['p_wilcoxon_holm'],5))
        cell(7,row,2,num(shared['mean_shared_incidents'],2));cell(7,row,3,effect(shared));cell(7,row,4,num(a['mean'],3,True))

# Table 7: T4 intentionally leaves tau blank because no speed benefit exists.
cell(6,0,5,'Thời gian tăng thêm chuẩn hóa / 100 ca (phút)')
for i,s in enumerate(scenarios):
    r=get(t4,s,'B4');dt=float(r['delta_t_min']);du=float(r['extra_unserved_per_100']);served=float(r['served_comparator'])
    assert dt>0 and du>0 and not r['tau_break_even_min']
    vals=[num(dt*60,1,True),num(dt/8*100,2),num(-du,2,True),num(du,2),num(dt*served,2),'Không có']
    for k,v in enumerate(vals):cell(6,i+1,k+1,v)
cell(6,0,2,'Mức tăng / SLA ca P1 (%)')

p(5,'Việc điện hóa đội xe cấp cứu bổ sung các ràng buộc về mức pin, dự trữ năng lượng và sạc vào những yêu cầu vốn có của điều phối cấp cứu: đáp ứng nhanh, ưu tiên ca nặng và chọn bệnh viện có đủ chuyên khoa, năng lực tiếp nhận. Nghiên cứu đánh giá việc tích hợp bốn yếu tố này trong một quyết định điều phối tại từng ca bằng mô phỏng. Phương pháp gồm bộ dữ liệu tổng hợp có kiểm soát trên địa bàn Thành phố Hồ Chí Minh (10 xe, 6 bệnh viện, 4 trạm sạc, 100 ca mỗi lần lặp), thời gian di chuyển tính trên mạng đường OpenStreetMap, mô phỏng sự kiện rời rạc và so sánh ghép cặp bốn chính sách: gần nhất, nhận biết bệnh viện, khả thi năng lượng tất định và chính sách tích hợp giải bằng quy hoạch nguyên hỗn hợp với ràng buộc ε. Thí nghiệm gồm 3 kịch bản × 30 lần lặp × 4 chính sách (360 lần chạy, không có lần chạy lỗi). So với hai chính sách đối chứng khả thi, chính sách tích hợp tăng thời gian đáp ứng trung bình 0,106–0,149 phút (khoảng 6,3–8,9 giây), với khoảng tin cậy bootstrap 95% đều nằm trên 0 và p Wilcoxon hiệu chỉnh Holm ≤ 0,00523 trong cả sáu so sánh. Trên tập ca cùng được phục vụ, mức tăng vẫn còn 0,116–0,154 phút. So với chính sách khả thi tất định, tỷ lệ phục vụ khả thi thấp hơn 0,37–1,10 điểm phần trăm; chênh lệch này có ý nghĩa thống kê sau hiệu chỉnh Holm chỉ ở kịch bản bình thường. Vì không có lợi ích về thời gian để bù số ca không phục vụ tăng thêm, không tồn tại ngưỡng hòa vốn dương theo mô hình đánh giá đã đặt ra. Kết quả không ủng hộ thay chính sách khả thi tất định bằng chính sách tích hợp ở cấu hình đã kiểm. Kết luận chỉ áp dụng cho mô hình mô phỏng với thời gian lưu thông tự do và năng lực bệnh viện giả lập; chưa hiệu chỉnh bằng dữ liệu thực địa và chưa cho phép suy ra hiệu quả lâm sàng.')
p(20,'Đóng góp gồm bốn phần: (i) công thức hóa quyết định tích hợp với hệ ràng buộc cứng lồng nhau và một mệnh đề cho phép phân biệt giới hạn của quy tắc chọn với ảnh hưởng của quỹ đạo trạng thái (mục 2.3); (ii) bộ dữ liệu chuẩn tổng hợp có kiểm soát cùng thí nghiệm ghép cặp với số ngẫu nhiên chung, 3 kịch bản × 30 lần lặp × 4 chính sách; (iii) định lượng chi phí về thời gian và khả năng phục vụ của chính sách tích hợp, kiểm tra điều kiện hòa vốn và ảnh hưởng chọn mẫu (mục 3.4–3.5); (iv) mã nguồn và quy trình khóa băm cho phép tái lập kết quả.')
p(54,'Hệ quả. Tại một trạng thái cho trước, B6 không thể cho thời gian đáp ứng nhỏ hơn B4. Mức tăng thời gian đáp ứng quan sát ở mục 3 phù hợp với giới hạn này; tuy nhiên, trong mô phỏng toàn ngày, các chính sách tạo ra quỹ đạo đội xe và tập ca được phục vụ khác nhau. Vì vậy so sánh trung bình cần được bổ sung bằng phân tích trên các ca cùng được phục vụ (mục 3.5), và không thể quy toàn bộ khác biệt cho một ràng buộc riêng lẻ.')
p(75,'Ghi chú: số liệu từ T1_absolute_means.csv, tính trên 30 lần lặp của thí nghiệm experiments/paired_30. Tỷ lệ đạt SLA có mẫu số là toàn bộ 100 ca; thời gian đáp ứng chỉ tính trên ca được phục vụ.')
p(76,'Ở B3–B6, thời gian đáp ứng trung bình nằm trong khoảng 5,06–5,44 phút, thấp hơn ngưỡng SLA ca P1 là 8 phút; so sánh trung bình gộp các mức ưu tiên này không chứng minh mọi ca P1 đạt SLA. Tỷ lệ phục vụ khả thi giảm từ 95,47–96,57% ở kịch bản bình thường xuống 91,40–91,77% ở cao điểm và 84,07–84,70% ở nhu cầu cao. B6 có thời gian đáp ứng cao hơn và tỷ lệ phục vụ khả thi thấp hơn B4 trong cả ba kịch bản; thời gian đáp ứng ở cao điểm và nhu cầu cao đều cao hơn bình thường.')
p(78,'Bảng 6 và Hình 3 trình bày hiệu ứng ghép cặp Δ̄ = B6 − đối chứng. Thời gian đáp ứng trung bình của B6 cao hơn cả B3 và B4 ở cả ba kịch bản, với mức tăng 0,106–0,149 phút (khoảng 6,3–8,9 giây) và mức tăng lớn nhất ở kịch bản nhu cầu cao. Cả sáu khoảng tin cậy bootstrap 95% của hiệu ứng thời gian đều nằm trên 0. So với B4, tỷ lệ phục vụ khả thi của B6 thấp hơn 1,10; 0,37 và 0,63 điểm phần trăm tương ứng ở các kịch bản bình thường, cao điểm và nhu cầu cao; mức bất định và kết luận sau hiệu chỉnh Holm cần được xét riêng cho từng so sánh.')
p(80,'Ghi chú: số liệu từ T2_paired_effects.csv; n = 30 cặp mỗi dòng. Δ̄ = B6 − đối chứng; giá trị dương ở thời gian đáp ứng và giá trị âm ở tỷ lệ phục vụ là bất lợi cho B6. p Wilcoxon được hiệu chỉnh Holm trong cùng họ 12 so sánh chính; KTC bootstrap là khoảng riêng lẻ, chưa hiệu chỉnh đồng thời.')
p(82,'Hình 3. Hiệu ứng ghép cặp của B6 lên thời gian đáp ứng trung bình; giá trị dương là B6 chậm hơn, thanh ngang là khoảng tin cậy bootstrap 95%.')
p(83,'Cần phân biệt khoảng tin cậy của hiệu ứng trung bình với kết luận kiểm định giả thuyết sau hiệu chỉnh nhiều so sánh. Cả sáu so sánh thời gian đáp ứng đều có p Wilcoxon hiệu chỉnh Holm < 0,05 (0,00007–0,00523), theo chiều bất lợi cho B6. Với tỷ lệ phục vụ khả thi, chỉ hai so sánh ở kịch bản bình thường đạt ngưỡng này: B6 − B3, p = 0,00059; B6 − B4, p = 0,00044. Bốn so sánh tỷ lệ ở cao điểm và nhu cầu cao chưa đạt ngưỡng sau hiệu chỉnh (p = 0,15524–0,37922); riêng nhu cầu cao so với B4, KTC bootstrap không chứa 0 nhưng p Holm = 0,15524. Kiểm định t ghép cặp sau hiệu chỉnh Holm cho cùng tập so sánh có ý nghĩa, hỗ trợ tính nhất quán của kết luận chính.')
p(84,'3.4 Chi phí về thời gian và khả năng phục vụ: kiểm tra hòa vốn')
p(85,'Bảng 7 và Hình 4 đặt hai chỉ tiêu của B6 so với B4 cạnh nhau. Với B4 và B6, mức giảm tỷ lệ phục vụ khả thi bằng đúng số ca không được phục vụ tăng thêm trên 100 ca: 1,10; 0,37 và 0,63 ca. Đây là chênh lệch ròng giữa hai quỹ đạo mô phỏng, không đồng nghĩa mọi ca được B4 phục vụ đều được B6 phục vụ; tính lồng nhau chỉ được bảo đảm tại cùng một trạng thái. Các ước lượng điểm cho thấy B6 vừa chậm hơn vừa phục vụ ít hơn; chênh lệch tỷ lệ sau hiệu chỉnh Holm chỉ có ý nghĩa ở kịch bản bình thường.')
p(86,'Bảng 7. Chi phí về thời gian và khả năng phục vụ của B6 so với B4')
p(87,'Ghi chú: số liệu từ T4_break_even.csv; S là số ca B4 thực sự phục vụ trung bình trên 100 ca (96,57; 91,77; 84,70). Thời gian tăng thêm chuẩn hóa bằng Δ̄t × S, là chỉ số mô tả trên cùng quy mô, không phải chênh lệch tổng thời gian quan sát vì hai chính sách phục vụ các tập ca khác nhau. Tệp T4 để trống τ∗ vì Δ̄t > 0 ở cả ba kịch bản.')
p(89,'Hình 4. Hiệu ứng của B6 so với B4: các ước lượng điểm cho thời gian đáp ứng cao hơn và tỷ lệ phục vụ thấp hơn; thanh ngang/dọc là KTC bootstrap 95% riêng lẻ.')
p(90,'Độ lớn. Thời gian đáp ứng của B6 tăng 6,5–8,9 giây so với B4, tương đương 1,36–1,86% ngưỡng SLA của ca P1 (8 phút) và 0,72–0,99% ngưỡng của ca P2 (15 phút). Số ca không được phục vụ tăng thêm có ước lượng điểm 0,37–1,10 trên 100 ca; chưa đủ bằng chứng sau hiệu chỉnh Holm để khẳng định mức tăng ở cao điểm và nhu cầu cao. Số ca B4 phục vụ trung bình là 96,57; 91,77 và 84,70, nên không sử dụng giả định S = 100 để tính hòa vốn.')
p(91,'Ngưỡng hòa vốn. Gọi Δ̄t = t̄B6 − t̄B4 là chênh lệch thời gian đáp ứng trung bình, S là số ca B4 phục vụ trên 100 ca và ΔU là số ca không phục vụ tăng thêm của B6. Chỉ khi Δ̄t < 0 và ΔU > 0 mới có thể xác định ngưỡng chậm thêm không âm của mỗi ca không phục vụ, theo chỉ số tổng thời gian chuẩn hóa:')
# Keep equation (11) native. Its numerator must respect the signed delta.
math=d.element.xpath('//m:oMath')[-1]
for t in math.iter(qn('m:t')):
    if t.text=='|':t.text='−'
    elif t.text=='| · S':t.text=' · S'
p(93,'Trong dữ liệu quan sát, Δ̄t > 0 và ΔU > 0 ở cả ba kịch bản, nên điều kiện áp dụng (11) không thỏa và không tồn tại ngưỡng hòa vốn dương. Thế trực tiếp vào biểu thức có dấu sẽ cho giá trị âm, không có ý nghĩa như một mức chậm thêm chấp nhận được. Hình 5 minh họa chỉ số Δ̄t × S + D × ΔU luôn dương với mọi giả định D ≥ 0; ngay cả khi chưa tính phạt cho ca không phục vụ (D = 0), B6 đã bất lợi về thời gian theo chỉ số này. Đây là phân tích mô tả, không mô phỏng thời gian chờ thực tế của ca không được phục vụ.')
p(95,'Hình 5. Chỉ số bất lợi về thời gian chuẩn hóa của B6 so với B4 theo mức chậm thêm giả định D của ca không phục vụ; cả ba đường không cắt 0 trên miền D ≥ 0.')
p(96,'Kết luận thực tiễn. Trong cấu hình đã kiểm, kết quả không ủng hộ thay B4 bằng B6: thời gian đáp ứng tăng có ý nghĩa thống kê ở cả ba kịch bản, trong khi tỷ lệ phục vụ không cho thấy lợi ích và thấp hơn có ý nghĩa ở kịch bản bình thường. Việc tích hợp thêm ràng buộc không tự bảo đảm cải thiện chỉ tiêu vận hành; cần hiệu chỉnh β và các ε, rồi đánh giá lại bằng thí nghiệm ghép cặp trước khi đề xuất áp dụng. Mô hình không lượng hóa lợi ích an toàn của hệ số đệm khi năng lượng thực tế bất định, nên chưa thể kết luận về ưu thế an toàn hay hiệu quả lâm sàng của B6. Không so sánh định lượng trực tiếp với [9] vì khác bối cảnh và cách đo.')
p(97,'3.5 Kiểm tra hiệu ứng trên tập ca cùng được phục vụ')
p(98,'Theo Mệnh đề 1, tại cùng một trạng thái B6 không thể có thời gian đáp ứng thấp hơn B4; tuy nhiên các trạng thái về sau khác nhau giữa hai chính sách. Để hạn chế ảnh hưởng do so sánh hai tập ca phục vụ khác nhau, Bảng 8 tính chênh lệch thời gian chỉ trên những ca cả B6 và đối chứng đều phục vụ trong từng lần lặp, sau đó lấy trung bình qua 30 cặp. Chỉ tiêu chẩn đoán số lần sạc sau nhiệm vụ cũng không hỗ trợ giả thuyết B6 giảm sạc so với B4: chênh lệch trung bình là +0,13; +0,23 và +0,33 lần/ngày, với p Wilcoxon hiệu chỉnh Holm trong họ chỉ tiêu phụ đều bằng 1,00000. Phân tích tập chung vẫn chịu ảnh hưởng lựa chọn bởi hai chính sách và không tách riêng tác động nhân quả của quy tắc chọn, quỹ đạo đội xe hay từng ràng buộc.')
p(100,'Bảng 8 cho thấy B6 vẫn chậm hơn trên tập chung ở cả sáu so sánh: Δ̄ = +0,116 đến +0,154 phút (khoảng 7,0–9,2 giây), với các KTC bootstrap 95% đều nằm trên 0; số ca cùng phục vụ trung bình là 82,47–94,97. Chiều hiệu ứng không đổi và độ lớn gần với kết quả trên toàn bộ ca phục vụ ở Bảng 6, nên kết quả bất lợi về thời gian không biến mất khi giữ cùng tập ca; bằng chứng này không xác lập riêng một cơ chế nhân quả.')
p(111,'Nghiên cứu đã xây dựng và kiểm chứng một quy trình mô phỏng – tối ưu cho điều phối xe cấp cứu điện, trong đó mức khẩn cấp, thời gian di chuyển, năng lực tiếp nhận của bệnh viện và trạng thái năng lượng được xét đồng thời ở từng quyết định. Thí nghiệm ghép cặp 3 kịch bản × 30 lần lặp × 4 chính sách (360 lần chạy, không lỗi) cho thấy chính sách tích hợp tăng thời gian đáp ứng trung bình 0,106–0,143 phút so với chính sách nhận biết bệnh viện và 0,108–0,149 phút so với chính sách khả thi tất định. Cả sáu KTC bootstrap 95% nằm trên 0 và p Wilcoxon hiệu chỉnh Holm ≤ 0,00523. So với chính sách khả thi tất định, tỷ lệ phục vụ khả thi thấp hơn theo ước lượng điểm 0,37–1,10 điểm phần trăm, tương ứng 0,37–1,10 ca không được phục vụ thêm trên 100 ca; chênh lệch sau hiệu chỉnh Holm có ý nghĩa chỉ ở kịch bản bình thường.')
p(112,'Kết luận định lượng quan trọng nhất là cấu hình tích hợp đã kiểm chưa đem lại lợi ích về hai chỉ tiêu vận hành chính. Mức tăng thời gian đáp ứng so với B4 là 6,5–8,9 giây và vẫn còn trên tập ca cùng được phục vụ, nên không thể diễn giải thành lợi ích tốc độ do chọn mẫu. Không có ngưỡng hòa vốn dương để bù số ca không phục vụ tăng thêm vì không có khoản tiết kiệm thời gian. Mệnh đề lồng nhau phù hợp với chiều hiệu ứng tại cùng trạng thái, còn phân tích hiện tại chưa tách được đóng góp của quỹ đạo đội xe và từng ràng buộc. Chính sách “gần nhất” không cùng tập khả thi nên chỉ dùng làm mốc mô tả.')
p(113,'Giá trị của nghiên cứu nằm ở công thức hóa quyết định tích hợp, thiết kế ghép cặp có kiểm soát và việc chỉ ra giới hạn của một cấu hình tích hợp, không phải một thuật toán mới hay bằng chứng về ưu thế của B6. Kết luận chỉ áp dụng cho mô hình mô phỏng với thời gian lưu thông tự do và năng lực bệnh viện giả lập, và không được mở rộng thành tuyên bố về hiệu quả lâm sàng. Các hướng tiếp theo gồm hiệu chỉnh thời gian di chuyển bằng dữ liệu giao thông của Thành phố Hồ Chí Minh, thay năng lực mô hình bằng dữ liệu tiếp nhận có nguồn gốc rõ ràng, quét tham số năng lượng và ε trong toàn bộ mô phỏng với kịch bản stress năng lượng, mô hình hóa bất định năng lượng thực tế và hàng chờ cho ca không được phục vụ, đồng thời báo cáo ảnh hưởng theo từng mức ưu tiên.')
p(117,'Mã nguồn, dữ liệu tổng hợp, cấu hình, tệp khóa băm và các tệp kết quả nhỏ được công bố tại https://github.com/nmtrucworking/siev-e-ambulance-research. Dữ liệu mạng đường © OpenStreetMap contributors (giấy phép ODbL). Kết quả thô của thí nghiệm 30 lần lặp ghép cặp không được đưa lên kho mã do dung lượng và có thể được cung cấp theo yêu cầu qua tác giả liên hệ (nmtruc.study@gmail.com), gồm bảng chỉ tiêu từng lần lặp và kết quả từng nhiệm vụ cần cho phân tích tập ca chung. Từ thư mục gốc của dự án, chạy python report-papers/reviewer_tables.py --exp experiments/paired_30 để tái lập bốn tệp T1–T4 trong report_exports/reviewer_tables, tương ứng Bảng 5, 6, 8 và 7.')
p(119,'Nghiên cứu này không nhận tài trợ riêng.')
p(141,'Fleet electrification adds battery-level, energy-reserve and charging constraints to the established requirements of emergency dispatch: fast response, priority for severe cases, and a hospital with the right specialty and receiving capacity. This study evaluates, by simulation, the integration of these four factors in a per-incident dispatch decision. The method combines a controlled synthetic benchmark for Ho Chi Minh City (10 vehicles, 6 hospitals, 4 charging stations, 100 incidents per replication), travel times from the OpenStreetMap road network, discrete-event simulation, and a paired comparison of four policies: nearest dispatch, hospital-aware dispatch, deterministic energy-feasible dispatch, and an integrated policy solved as a mixed-integer program with ε-constraints. The experiment comprised 3 scenarios × 30 replications × 4 policies (360 runs, none failed). Relative to the two feasible comparators, the integrated policy increased mean response time by 0.106–0.149 min (about 6.3–8.9 s); all six 95% bootstrap confidence intervals were above zero, with Holm-adjusted Wilcoxon p ≤ 0.00523. The increase remained 0.116–0.154 min among incidents served by both policies. Its feasible service rate was 0.37–1.10 percentage points lower than that of the deterministic energy-feasible policy; this difference was significant after Holm adjustment only in the normal scenario. With no time saving to offset the additional unserved incidents, no positive break-even threshold exists under the proposed evaluation model. These results do not support replacing deterministic energy-feasible dispatch with the integrated policy at the tested settings. Conclusions apply only to the simulation model with free-flow travel times and simulated hospital capacity; no field calibration was performed and no clinical effectiveness can be inferred.')

# Replace only the three quantitative image parts; keep their size and anchors.
for idx in [2,3,4]:
    rid=d.inline_shapes[idx]._inline.graphic.graphicData.pic.blipFill.blip.embed
    d.part.related_parts[rid]._blob=(WORK/f'final_figure_{idx+1}.png').read_bytes()

# Clear all resolved highlights; repeat table headers and avoid splitting data rows.
for e in d.element.xpath('//w:highlight'):e.getparent().remove(e)
from docx.oxml import OxmlElement
for table in d.tables:
    pr=table.rows[0]._tr.get_or_add_trPr()
    if not pr.xpath('./w:tblHeader'):pr.append(OxmlElement('w:tblHeader'))
    for row in table.rows:
        pr=row._tr.get_or_add_trPr()
        if not pr.xpath('./w:cantSplit'):pr.append(OxmlElement('w:cantSplit'))
d.save(TARGET)
check=Document(TARGET)
assert len(check.tables)==9 and len(check.inline_shapes)==5
assert len(check.element.xpath('//m:oMath'))==11
assert [etree.tostring(m) for m in check.element.xpath('//m:oMath')[:10]]==original_math[:10]
full='\n'.join(p.text for p in check.paragraphs)+'\n'+'\n'.join(c.text for t in check.tables for r in t.rows for c in r.cells)
for marker in ['[●]','Tác giả bổ sung','Tác giả điền','sẽ được thêm','≈ 30,8','≈ 9,8','≈ 23,7']:
    assert marker not in full,marker
assert not check.element.xpath('//w:highlight')
(WORK/'validation.json').write_text(json.dumps({'tables':9,'figures':5,'native_equations':11,'equations_1_to_10_unchanged':True,'equation_11_signed_numerator':True,'remaining_highlights':0,'time_effect_direction':'B6 slower in all six comparisons, also on shared incidents','positive_break_even_threshold':False},ensure_ascii=False,indent=2))
print(TARGET)
