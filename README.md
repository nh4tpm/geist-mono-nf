# Geist Mono NF

Một family duy nhất cho tiếng Việt, tiếng Nhật và icon Nerd Fonts. Không cần chọn biến thể khi build.

Cả kiểu đứng và nghiêng dùng trục `wght` tăng 50 so với Geist Mono gốc, tối đa 900. Regular là 450, Medium 550 và Bold 750. Black và Black Italic giữ nguyên bản tĩnh 900. Giữ tên kiểu và cờ Bold/Italic. Icon và chữ Nhật giữ nguyên độ đậm. Test dùng bản nội suy tương ứng làm mốc so sánh.

Để chừa chỗ cho dấu tiếng Việt in hoa, ascent của cả 18 kiểu là 1160 trên 1000 đơn vị/em. Descent và khoảng cách bổ sung giữa dòng giữ nguyên, nên chiều cao dòng tăng khoảng 12%. Test yêu cầu tối thiểu 70 đơn vị trống trên các chữ hoa U+1EA0–U+1EF8 và kiểm tra hai vạch Powerline U+E0B0, U+E0B2 phủ chiều cao dòng.

Cần Python 3.10+, venv và curl. Chạy từ thư mục dự án.

```sh
./build.sh
```

Mỗi lần chạy sẽ hỏi GitHub bản stable mới nhất của [Geist](https://github.com/vercel/geist-font/releases) và [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts/releases). ZIP nguồn được cache theo tag trong .cache. Để chọn phiên bản và kiểm tra lại bản phát hành chạy

```sh
./build.sh --geist v1.10.0 --nerd v3.5.1
(cd dist && shasum -a 256 -c *.sha256)
.venv/bin/python verify_release.py dist/GeistMonoNF-v1.10.0-nf-v3.5.1.zip
```

Giải nén ZIP trong dist, chọn 18 TTF trong Font Book và cài đặt. Chọn **Geist Mono NF** trong terminal. Khi nâng cấp, thay bản NF cũ để tránh trùng tên. Chỉ hỗ trợ TTF tĩnh. Icon từ Symbols Nerd Font Mono có độ rộng một ô, dùng cùng nét cho mọi weight. Ký tự gốc và Nerd Fonts được ưu tiên khi trùng mã.

Glyph Nhật lấy từ [BIZ UDGothic](https://github.com/google/fonts/tree/6ce172f74aa355ea43eb964fa4a91570a4d3064d/ofl/bizudgothic), cố định phiên bản trong japanese.py. Từ SemiBold trở lên dùng nét Bold, còn lại dùng Regular. Chữ Nhật giữ dáng đứng ở cả kiểu Italic. Kana nửa chiều rộng dùng một ô, kana toàn chiều rộng và kanji dùng hai ô. Phạm vi hỗ trợ là văn bản ngang, không bao gồm mọi chữ Hán hiếm hoặc tính năng dàn trang dọc.

Build dừng trước khi xuất ZIP mới nếu test lỗi. Test so sánh ánh xạ Unicode, thứ tự, outline, hinting, metrics của glyph gốc, bảng layout, thông số dòng và style. Kiểm tra icon có nét và nằm trong ô. Nếu upstream đổi cấu trúc ZIP hoặc số style cần rà soát lại script. Kiểm tra hiển thị thực tế trong terminal với

```sh
printf '|ABCDEF|日本語|ｱｲｳｴｵｶ|あいう|\nTiếng Việt ẮẰẲẴẶ ẤẦẨẪẬ ẾỀỂỄỆ ỐỒỔỖỘ ệđ 0O 1Il -> != |\uE0B0|\uF120|\U000F0001|\n'
```

Workflow GitHub Actions chạy thủ công hoặc mỗi thứ Hai trên nhánh mặc định. Khi cả hai lượt kiểm tra thành công, workflow tạo GitHub Release nếu chưa có tag tương ứng với cặp phiên bản. Dùng repo riêng tư cho nhu cầu cá nhân. ZIP kèm OFL và LICENSE từ ba gói nguồn.
