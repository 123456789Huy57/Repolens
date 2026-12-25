# RepoLens

Dán link một repo GitHub công khai để biết README còn thiếu gì. Phần kiểm tra bằng luật luôn chạy được. Nếu có khóa AI, app hiện thêm nhận xét của AI bên cạnh để so.

Dự án cá nhân của Nguyễn Quang Huy, 06/2026.

Bản chạy thử: https://repolens-mrnjjv4uzmcvaltef6vtmn.streamlit.app/

![Kiểm tra README của repo BI10: thấy 6 trên 10 mục, chụp ngày 25/12/2026](docs/kiem-tra-readme.jpg)

## Hai cách xem một README

| | Kiểm tra bằng luật | Nhận xét của AI |
|---|---|---|
| Trả lời câu hỏi | README có mục này không, ở dòng nào | Trình bày có rõ không, nên sửa gì |
| Đọc | Toàn bộ README | 2.500 ký tự đầu |
| Kết quả | Chạy lại vẫn như cũ | Mỗi lần gọi có thể khác |
| Cần | Không cần khóa | Khóa OpenRouter |

Mười mục được kiểm tra: tên dự án, mô tả ngắn, ảnh, link chạy thử, phần cài đặt, lệnh để chép, test, công nghệ, giới hạn và giấy phép. Luật nhận từ khóa tiếng Anh và tiếng Việt. Mục nào nằm sau phần AI đọc thì app ghi rõ, để người xem biết vì sao AI không nhắc tới.

## Cách hoạt động

1. Kiểm tra link và lấy tên chủ repo, tên repo.
2. Gọi GitHub API để lấy sao, fork, ngôn ngữ, giấy phép và README. Hết lượt gọi API thì đọc thẳng file README.
3. Chạy 10 luật và hiện kết quả, mục thiếu xếp lên trước.
4. Nếu người dùng bật "Add an AI review", gửi prompt yêu cầu đủ 7 phần tới DeepSeek qua OpenRouter và hiện bản nhận xét cạnh kết quả luật.

Khi GitHub không trả lời, người dùng có thể dán nội dung README hoặc bấm "Try it on RepoLens's own README". Nút này đọc `README.md` trong thư mục app, không cần mạng.

## Giới hạn

- Luật chỉ biết một mục có mặt hay không, không biết mục đó viết tốt hay đúng. Từ khóa lạ có thể bị bỏ sót.
- Luật vẫn nhầm, nhất là luật ảnh. Xem số đo ở mục dưới.
- AI chỉ đọc README, không đọc mã nguồn. Điểm số phản ánh cách trình bày dự án, không phải chất lượng code.
- README dài hơn 2.500 ký tự thì AI không thấy phần sau.
- GitHub API không đăng nhập có giới hạn số lượt gọi mỗi giờ.

## Độ đúng của luật ảnh và luật link chạy thử

Hai luật này dễ nhầm nhất: logo bị tính là ảnh màn hình, trang tài liệu trên `github.io` bị tính là bản chạy thử. Ngày 25/12/2026 mình lập bộ 83 README công khai trên npm và PyPI, gán nhãn, chia đôi trước khi sửa luật. Nửa đầu dùng để sửa, nửa sau chỉ dùng để chấm.

Kết quả trên nửa chỉ dùng để chấm:

| Luật | Trước, precision | Sau, precision | Trước, recall | Sau, recall |
|---|---:|---:|---:|---:|
| Link chạy thử (39 README, 18 có demo) | 15/16 = 0,94 | 15/15 = 1,00 | 15/18 = 0,83 | 15/18 = 0,83 |
| Ảnh màn hình (40 README, 9 có ảnh) | 9/32 = 0,28 | 7/13 = 0,54 | 9/9 = 1,00 | 7/9 = 0,78 |

- Luật ảnh bớt nhận nhầm logo và huy hiệu, đổi lại bỏ sót 2 ảnh thật. Gần một nửa số lần báo có ảnh vẫn sai.
- Bộ này cố ý lấy nhiều dự án có demo. Trên README thư viện bình thường, nơi ít dự án có demo, bản cũ của luật link chỉ đúng khoảng một phần ba số lần báo có.
- **AI gán nhãn, chưa có người soát.** Cùng một AI gán nhãn cả bộ rồi sửa luật, nên nửa sau chưa phải bộ chấm độc lập. Mẫu nhỏ, nên chênh lệch vài README là đổi nhiều phần trăm.
- README nào không nói rõ có demo hay không thì để trống nhãn, không tính vào bảng.

Chạy lại: `python eval/score_rules.py`. Cần mạng ở lần đầu, script tải đúng phiên bản ghi trong `eval/labels.json`.

## Chạy thử

Cần Python 3.11 trở lên.

```bash
git clone https://github.com/123456789Huy57/Repolens.git
cd Repolens
pip install -r requirements.txt
streamlit run app.py
```

Muốn có nhận xét của AI thì cần một khóa [OpenRouter](https://openrouter.ai). Tạo file `.env` (đã có trong `.gitignore`):

```env
OPENROUTER_API_KEY=key-của-bạn
```

Khi đưa lên Streamlit Community Cloud, đặt `OPENROUTER_API_KEY` trong Settings, mục Secrets.

## Kiểm tra

```bash
pip install pytest
python -m pytest -q
```

Test dùng dữ liệu giả, không cần mạng và không cần key.

## Cấu trúc

```
app.py               Giao diện Streamlit
repolens/checks.py   10 luật kiểm tra README, không dùng mạng
repolens/github.py   Đọc link, thông tin repo và README
repolens/review.py   Prompt, gọi model và đọc điểm
assets/style.css     Giao diện
tests/               Test từng phần và luồng chính
eval/                Nhãn của 83 README và script chấm luật
```

## Thay đổi

- 25/12/2026, vòng sau: sửa luật ảnh và luật link chạy thử theo bộ README có nhãn, ghim phiên bản thư viện. Phần này làm cùng AI.
- 25/12/2026: thêm kiểm tra bằng luật, dán README và nút xem thử; tách logic khỏi giao diện. Phần này làm cùng AI.

## Giấy phép

MIT.
