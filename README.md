# Piko. — Banking Risk News (Online)

Bản triển khai từ Piko Inter. Dùng GitHub Pages, Actions, OpenAI Responses API (web search). Không cần máy tính cá nhân bật.

## Thiết lập
1. Tạo repository công khai `piko` tại https://github.com/new. Tạo README nếu muốn.
2. Upload `index.html`, `briefs.json`, `update.py`, `README.md` ở thư mục gốc repository. Trong GitHub, chọn Add file → Create new file, nhập tên `.github/workflows/piko.yml`, dán nguyên nội dung file workflow trong gói này. Commit vào `main`. Nếu dùng GitHub Desktop có thể copy toàn bộ thư mục, gồm `.github` (ẩn trên Mac), rồi commit/push.
3. Settings → Pages → Build and deployment → Source → GitHub Actions.
4. Tạo API key tại https://platform.openai.com/api-keys, thiết lập thanh toán/credits nếu cần tại https://platform.openai.com/settings/organization/billing/overview. Không đưa key vào HTML hoặc repository.
5. Settings → Secrets and variables → Actions → New repository secret: tên `OPENAI_API_KEY`, giá trị là key. Có thể đặt repository variable `OPENAI_MODEL` nếu muốn model khác tương thích web_search; mặc định gpt-5.6.
6. Actions → Piko daily news → Run workflow → generate → Run workflow. Nếu chỉ thử hosting trước khi có key, chọn publish_only. Kiểm tra cả job update và deploy màu xanh. Settings → Pages sẽ có URL chính thức (ví dụ https://USERNAME.github.io/piko/).
7. Lịch mặc định: 01:00 UTC = 08:00 GMT+7 mỗi ngày. GitHub có thể trì hoãn lịch và API cần thời gian xử lý. Với repo công khai không hoạt động 60 ngày, lịch có thể tự tắt; các lần lưu bản tin thành công thường tạo commit. Kiểm tra Actions nếu bản tin chưa lên. Workflow không ghi đè bản tin đã tạo cùng ngày khi chạy lại; nếu cần tạo lại, chỉnh thủ công với quyền quản trị.

## Dữ liệu và kiểm soát
- `briefs.json` lưu lịch sử công khai. Bản lưu có sẵn từ phiên bản trước, chưa tái kiểm chứng trong lần đóng gói này.
- `update.py` tìm kiếm nguồn trong whitelist; đối chiếu URL với dữ liệu trả về từ công cụ tìm kiếm, kiểm tra schema/ngày/mức độ và URL trùng. Không đảm bảo kiểm chứng hoàn toàn mọi nội dung; người vận hành cần rà soát định kỳ. Nếu API lỗi hoặc dữ liệu sai, workflow dừng, giữ website đã xuất bản trước đó. Lịch quét 24 giờ kết thúc 08:00; chạy thủ công trước 08:00 sẽ dùng phần thời gian đã qua, không có dữ liệu tương lai.
- Trình duyệt đồng bộ kho chung khi mở và mỗi 5 phút. Dấu trang và bản nhập JSON thủ công vẫn ở thiết bị riêng. Không đưa dữ liệu bí mật vào repo công khai. Nguồn tin và nội dung bản tin hiển thị là công khai; API key không được xuất bản.
- ChatGPT task hiện có chạy riêng, không liên kết tự động với workflow này; cân nhắc tạm dừng sau khi kiểm tra hệ thống online thành công nếu không cần hai bản tin.
- Chi phí API tính riêng. Theo dõi usage và giới hạn chi tiêu phù hợp.

Kiểm tra local: `python3 update.py --build-only` rồi mở `site/index.html` hoặc chạy `python3 -m http.server 8000 --directory site`.
