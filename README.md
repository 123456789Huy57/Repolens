# RepoLens

Dán link một repo GitHub công khai, AI đọc phần README và trả về nhận xét: dự án làm gì, dùng công nghệ gì, điểm mạnh, điểm yếu, ấn tượng với nhà tuyển dụng, ba việc nên sửa và điểm trên 10.

Dự án cá nhân của Nguyễn Quang Huy, 06/2026.

Bản chạy thử: https://repolens-mrnjjv4uzmcvaltef6vtmn.streamlit.app/

## Cách hoạt động

1. Kiểm tra link và lấy tên chủ repo, tên repo.
2. Gọi GitHub API để lấy thông tin chung: sao, fork, ngôn ngữ, giấy phép.
3. Lấy README, giữ 2.500 ký tự đầu.
4. Gửi prompt yêu cầu đủ 7 phần tới DeepSeek qua OpenRouter.
5. Đọc điểm trong câu trả lời và hiển thị cùng bản nhận xét.

## Giới hạn

- AI chỉ đọc README, không đọc mã nguồn. Điểm số phản ánh cách trình bày dự án, không phải chất lượng code.
- README dài hơn 2.500 ký tự bị cắt phần sau.
- GitHub API không đăng nhập có giới hạn số lượt gọi mỗi giờ.

## Chạy thử

Cần Python 3.11 trở lên và một key [OpenRouter](https://openrouter.ai).

```bash
git clone https://github.com/123456789Huy57/Repolens.git
cd Repolens
pip install -r requirements.txt
```

Tạo file `.env` (đã có trong `.gitignore`):

```env
OPENROUTER_API_KEY=key-của-bạn
```

```bash
streamlit run app.py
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
app.py              Toàn bộ ứng dụng Streamlit
tests/test_app.py   Test đọc link, đọc điểm, prompt và luồng chính
.streamlit/         Màu giao diện
requirements.txt
```

## Giấy phép

MIT.
