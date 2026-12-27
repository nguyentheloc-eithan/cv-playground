// English interface. Open the page with ?lang=en (the browser remembers it); ?lang=vi goes back to Vietnamese.
// The app and config/platform.yaml write Vietnamese; this file replaces it on the page. The downloaded report stays Vietnamese.
const EXACT = {
  // page
  'Tới nội dung chính': 'Skip to the main content', 'Thiết bị': 'Devices', 'Thiết bị mới': 'New device', 'Toàn bộ thiết bị': 'All devices', 'Không kết nối được máy chủ. Hãy chạy lại ./run.sh.': 'Cannot reach the server. Run ./run.sh again.',
  'Có lỗi, hãy thử lại.': 'Something went wrong, try again.', 'Đủ': 'Complete', 'Một phần': 'Partial', 'Thiếu': 'Missing', 'Tổng quan': 'Overview', 'Kế hoạch': 'Plan', 'Thiếu và cần': 'Missing and needed', 'Lệnh và dữ liệu': 'Commands and data', 'Cách tính điểm': 'How the score works',
  'Không đọc được': 'Cannot read', 'Đang đọc': 'Reading', 'Tên thiết bị': 'Device name', 'Loại thiết bị': 'Device type', 'Tự nhận biết': 'Detect automatically', 'Giao thức': 'Protocol', 'Địa chỉ IP hoặc tên máy': 'IP address or host name', 'Cổng mạng': 'Network port',
  'Có thiết bị thật để thử': 'A real device is available for testing', 'Đã có tài khoản hoặc khóa': 'An account or key is available', 'Mạng đã tới được thiết bị': 'The network reaches the device', 'Bỏ': 'Remove', 'Kéo tài liệu vào đây': 'Drop documents here',
  'Thông số phần cứng, tài liệu API, giao thức, bảng thanh ghi. PDF, Word, Excel, OpenAPI, văn bản. Tối đa 40 MB.': 'Datasheets, API documents, protocols, register maps. PDF, Word, Excel, OpenAPI, text. 40 MB at most.', 'Chọn tệp': 'Choose files',
  'Ví dụ: cổng 502, Modbus TCP, địa chỉ thiết bị 1': 'For example: port 502, Modbus TCP, device address 1', 'Hoặc dán nội dung': 'Or paste text', 'Đừng nhập mật khẩu hay khóa bí mật.': 'Do not enter passwords or secret keys.', 'Thông tin bạn đã biết': 'What you already know',
  'Không bắt buộc. Để trống thì hệ thống tìm trong tài liệu.': 'Optional. Anything left empty is looked up in the documents.', 'Phân tích': 'Analyse', 'Thiết bị này tích hợp được tới đâu?': 'How well can this device be integrated?',
  'Đưa tài liệu vào, nhận lại: thiết bị là gì, phần trăm khả năng tích hợp, còn thiếu gì, cần gì và kế hoạch. Tài liệu chỉ được đọc trên máy này, không có lệnh nào gửi tới thiết bị.': 'Add its documents and get back what the device is, how well it fits in percent, what is missing, what you need and a plan. Documents are read on this computer only, and no command is sent to a device.',
  'Thử với tài liệu mẫu:': 'Try a sample document:', 'Khóa cổng': 'Gate lock', 'Bệ quay': 'Pan-tilt unit', 'Tờ quảng cáo cảm biến': 'Sensor brochure', 'chưa thấy lệnh trong tài liệu': 'no command found in the documents',
  'Nên viết driver nào trước': 'Which driver to write first', 'Không có thiết bị nào đang chờ driver.': 'No device is waiting for a driver.', 'Kịch bản tự động có thể làm': 'Possible automations', '! Chờ driver': '! Needs a driver', '! Cần xác nhận': '! To confirm', 'Khi:': 'When:', 'Thì:': 'Then:',
  'Thiết bị này có thể gây tai nạn: phải thử an toàn trước khi để chạy tự động.': 'This device can cause an accident: test it safely before it runs on its own.', 'Chưa có cặp thiết bị nào khớp. Thêm ví dụ một cảm biến và một công tắc.': 'No two devices match yet. Add a sensor and a switch, for example.',
  'Chọn giao thức': 'Choose a protocol', 'Nhập câu trả lời của hãng': "Enter the maker's answer", 'Lưu': 'Save', 'Nên làm gì trước': 'What to do first', 'Xếp theo mức tăng điểm. Điểm tính với giả định các bước phía trên đã xong.': 'Ordered by gain. Each score assumes that the steps above it are done.',
  'Cần kiểm tra lại': 'To double-check', 'Thiết bị là gì': 'What the device is', 'Nguyên văn trong': 'Quoted from', '(không bắt buộc)': '(optional)', 'Tài liệu đã đọc': 'Documents read', 'Còn thiếu': 'Still missing',
  'Có câu trả lời thì nhập vào, điểm sẽ tính lại ngay. Đừng nhập mật khẩu.': 'Enter an answer and the score is updated at once. Do not enter passwords.', 'Không thiếu gì.': 'Nothing is missing.', 'Bạn đã nhập. Xóa trắng rồi Lưu để bỏ.': 'You entered this. Clear it and save to remove it.', 'Cần chuẩn bị': 'What you need',
  'Bổ sung tài liệu': 'Add documents', 'Đọc lại các tài liệu đã có:': 'Read the current documents again:', 'Đọc lại': 'Read again', 'Đọc thêm': 'Read more', 'Đọc': 'Read', 'Ghi': 'Write', 'Lệnh': 'Command', 'Loại': 'Type', 'Mô tả': 'Description', 'Nguồn': 'Source', 'Dữ liệu': 'Data', 'Tên': 'Name', 'Địa chỉ': 'Address', 'Kiểu': 'Data type', 'Đơn vị': 'Unit', 'Quyền': 'Access',
  'Đọc tự động từ tài liệu. Kỹ sư phải đối chiếu với trang gốc trước khi gửi lệnh tới thiết bị.': 'Read automatically from the documents. An engineer must check it against the original page before any command is sent to a device.', 'Không thấy lệnh hay dữ liệu nào': 'No commands or data found', 'Hãy xin hãng tài liệu API, giao thức hoặc bảng thanh ghi.': 'Ask the maker for the API, protocol or register map.',
  'Con số này nghĩa là gì': 'What this number means', 'Đây là bảng chấm điểm cố định, không phải dự đoán xác suất thành công. Điểm của từng mục và danh sách giao thức nền tảng hỗ trợ là giả định ban đầu, đặt trong config/platform.yaml.': 'This is a fixed checklist, not a prediction of success. The points of each item and the list of supported protocols are first assumptions, set in config/platform.yaml.',
  'Sửa thông tin': 'Edit details', 'Hủy': 'Cancel', 'Xóa thiết bị': 'Delete device', 'Tài liệu có rất ít chữ.': 'The document has very little text.', 'Bộ đọc hiểu tốt nhất tài liệu tiếng Anh, nên có thể bỏ sót.': 'The reader works best on English documents, so it may miss things.', 'Không đọc được tài liệu': 'Cannot read the document', 'Đang đọc tài liệu': 'Reading the documents',
  'Tài liệu dài hoặc bản chụp có thể mất vài phút.': 'Long or scanned documents can take a few minutes.', 'Xóa và làm lại': 'Delete and start again', 'Mô tả thiết bị theo chuẩn W3C Thing Description, bản nháp': 'Draft device description in the W3C Thing Description standard', 'Tải bản mô tả': 'Download description', 'Tải báo cáo': 'Download report',
  'Khả năng tích hợp, tính theo bảng điểm': 'Integration fit, from the checklist', 'Tài liệu đủ': 'Documents', 'Nền tảng sẵn': 'Platform', 'Kết quả': 'Result', 'Không tải được': 'Cannot load', 'Không tìm thấy thiết bị': 'Device not found', 'Về trang đầu': 'Back to the start', 'Bộ đọc: sẵn sàng': 'Reader: ready', 'Bộ đọc: sẵn sàng, có mô hình hỗ trợ': 'Reader: ready, with a helper model', '✕ Bộ đọc chưa chạy, hãy chạy ./run.sh': '✕ The reader is not running, run ./run.sh', 'cần xác nhận': 'to confirm',
  // platform.yaml
  'Modbus (chưa rõ RTU hay TCP)': 'Modbus (RTU or TCP unclear)', 'TCP riêng của hãng': 'proprietary TCP', 'UDP riêng của hãng': 'proprietary UDP', 'Cổng nối tiếp': 'Serial port', 'Bộ chuyển RS-485 sang Ethernet hoặc USB': 'RS-485 to Ethernet or USB adapter', 'Bộ chuyển cổng nối tiếp sang USB hoặc Ethernet': 'Serial to USB or Ethernet adapter', 'Bộ chuyển CAN sang USB hoặc Ethernet': 'CAN to USB or Ethernet adapter', 'Cổng Bluetooth đặt gần thiết bị': 'Bluetooth gateway near the device', 'Bộ trung tâm Zigbee': 'Zigbee hub', 'Bộ trung tâm Z-Wave': 'Z-Wave hub', 'Cổng LoRaWAN và máy chủ mạng': 'LoRaWAN gateway and network server',
  'Cất cánh': 'Take off', 'Hạ cánh': 'Land', 'Di chuyển': 'Move', 'Dừng khẩn cấp': 'Emergency stop', 'Đọc trạng thái': 'Read the state', 'Hình trực tiếp': 'Live picture', 'Thiết bị phát hiện drone': 'Drone detector', 'Nhận drone phát hiện được': 'Receive detected drones', 'Vị trí của drone': 'Drone position', 'Trạng thái thiết bị': 'Device state', 'Bật và tắt': 'Switch on and off', 'Chụp ảnh': 'Take a picture', 'Quay quét': 'Pan and tilt', 'Báo sự kiện': 'Report events', 'Bệ quay quét': 'Pan-tilt unit', 'Quay tới vị trí': 'Move to a position', 'Dừng': 'Stop', 'Đọc vị trí': 'Read the position', 'Về vị trí gốc': 'Return home', 'Khóa / cửa': 'Lock / door', 'Mở khóa': 'Unlock', 'Khóa lại': 'Lock', 'Nhật ký ra vào': 'Access log', 'Công tắc / rơ-le': 'Switch / relay', 'Đèn': 'Light', 'Độ sáng': 'Brightness', 'Đồng hồ đo': 'Meter', 'Đọc giá trị tức thời': 'Read the current value', 'Đọc tổng tích lũy': 'Read the total', 'Số sê-ri': 'Serial number', 'Cảm biến': 'Sensor', 'Đọc giá trị đo': 'Read the measured value', 'Ngưỡng báo động': 'Alarm threshold', 'Cánh tay robot': 'Robot arm', 'Động cơ / biến tần': 'Motor / inverter', 'Chạy': 'Run', 'Điều hòa / nhiệt độ': 'Air conditioning / temperature', 'Đặt nhiệt độ': 'Set the temperature', 'Đọc nhiệt độ': 'Read the temperature', 'Đọc mục tiêu': 'Read targets', 'Bật và tắt phát': 'Switch transmission on and off', 'Định vị': 'Positioning', 'Đọc tọa độ': 'Read the coordinates', 'Bộ điều khiển / gateway': 'Controller / gateway', 'Đọc dữ liệu': 'Read data', 'Ghi lệnh': 'Write commands', 'Thiết bị khác': 'Other device',
  'Hé cửa thì bật đèn': 'Door opens: light on', 'Có chuyển động thì bật đèn': 'Motion: light on', 'Cửa mở thì chụp ảnh': 'Door opens: take a picture', 'Có chuyển động thì quay camera theo': 'Motion: camera follows', 'Vượt ngưỡng đo thì đóng hoặc ngắt công tắc': 'Reading over the limit: operate a switch', 'Chỉnh điều hòa theo cảm biến': 'Set the air conditioning from a sensor', 'Dùng điện quá mức thì ngắt tải': 'Too much power in use: switch the load off', 'Không thay cho aptomat bảo vệ.': 'Does not replace a circuit breaker.', 'Phát hiện drone thì quay camera tới': 'Drone detected: point the camera at it',
  // planner.py: names used inside sentences
  'không cần đăng nhập': 'no login needed', 'tên và mật khẩu (Basic)': 'user name and password (Basic)', 'tên và mật khẩu (Digest)': 'user name and password (Digest)', 'tên và mật khẩu': 'user name and password', 'mã truy cập (Bearer token)': 'access token (Bearer)', 'khóa API': 'API key', 'chứng chỉ riêng': 'client certificate', 'tốc độ': 'baud rate', 'số bit dữ liệu': 'data bits', 'địa chỉ thiết bị': 'device address', 'cấu trúc khung': 'frame layout', 'thứ tự byte': 'byte order', 'mã kiểm tra lỗi': 'checksum', 'mã lỗi': 'error codes', 'thời gian chờ': 'timeout', 'tín hiệu giữ kết nối': 'heartbeat', 'nhịp gửi nhận': 'message rate', 'giao thức còn thiếu': 'the missing protocol', 'chưa rõ giao thức': 'unknown protocol',
  'Sẵn sàng tích hợp': 'Ready to integrate', 'Tích hợp được, cần bổ sung': 'Can be integrated, more details needed', 'Rủi ro cao, còn thiếu nhiều': 'High risk, a lot is missing', 'Chưa đủ thông tin': 'Not enough information', 'Khả thi cao, cần viết thêm phần driver': 'Very feasible, part of the driver must be written',
  'Chưa biết giao thức, nên không quá 25%': 'the protocol is unknown, so 25% at most', 'Chưa có danh sách lệnh, nên không quá 40%': 'there is no command list, so 40% at most', 'Nền tảng chưa có driver cho giao thức này, nên không quá 55%': 'the platform has no driver for this protocol, so 55% at most', 'Chưa rõ cấu trúc bản tin, nên không quá 60%': 'the message layout is unknown, so 60% at most', 'Chưa rõ cách dừng an toàn, nên không quá 75%': 'the safe stop is unknown, so 75% at most',
  'Biết rõ thiết bị là gì': 'The device is identified', 'Chưa rõ loại thiết bị': 'The device type is unclear', 'Thiết bị này thuộc loại nào, mã sản phẩm và phiên bản firmware là gì?': 'What type of device is it, and what are its product code and firmware version?', 'Biết loại thiết bị thì mới biết nền tảng cần những lệnh nào.': 'The type decides which commands the platform needs.',
  'Giao thức điều khiển': 'Control protocol', 'Thiết bị cho phần mềm bên ngoài điều khiển qua giao thức nào (HTTP, MQTT, Modbus, TCP...)?': 'Which protocol lets other software control the device (HTTP, MQTT, Modbus, TCP...)?', 'Không biết giao thức thì không thể nói chuyện với thiết bị.': 'Without the protocol there is no way to talk to the device.', 'Không thấy tài liệu nói thiết bị dùng giao thức nào': 'The documents do not say which protocol it uses', 'Tài liệu chưa nói rõ biến thể của giao thức': 'The documents do not say which variant of the protocol',
  'Thông số cổng nối tiếp': 'Serial port settings', 'Tốc độ (baud), parity, stop bit và địa chỉ mặc định là bao nhiêu?': 'What are the baud rate, parity, stop bits and default address?', 'Địa chỉ và cổng mạng': 'Network address and port', 'Thiết bị nghe ở cổng mạng nào? Địa chỉ mặc định, cách đổi địa chỉ?': 'Which network port does it listen on? What is the default address, and how is it changed?', 'Cách đăng nhập': 'Login method', 'Thiết bị xác thực bằng cách nào? Ai cấp tài khoản hoặc khóa?': 'How does the device authenticate? Who issues the account or key?',
  'Danh sách lệnh': 'Command list', 'Xin tài liệu API hoặc giao thức (ICD), hoặc bảng thanh ghi đầy đủ.': 'Ask for the API or protocol document (ICD), or the full register map.', 'Kiểu dữ liệu và đơn vị': 'Data types and units', 'Kiểu dữ liệu, đơn vị, khoảng giá trị và hệ số nhân của từng trường?': 'What are the data type, unit, range and scale of each field?', 'Cấu trúc bản tin': 'Message layout', 'Lỗi và nhịp gửi nhận': 'Errors and message rate', 'Dừng an toàn': 'Safe stop',
  'Khi mất kết nối hoặc mất điện, thiết bị dừng, giữ nguyên hay chạy tiếp? Có nút dừng khẩn cấp không?': 'When the connection or power is lost, does the device stop, hold or keep running? Is there an emergency stop?', 'Có cách để thử': 'A way to test', 'Có thể mượn thiết bị mẫu, bộ mô phỏng hoặc máy chủ thử không?': 'Can you borrow a sample device, a simulator or a test server?', 'Nền tảng hỗ trợ giao thức': 'The platform supports the protocol', 'Cần viết thêm phần riêng cho thiết bị': 'A part for this device must be written', 'Cần viết thêm phần riêng cho thiết bị.': 'A part for this device must be written.',
  'Bạn': 'You', 'Quản trị mạng': 'Network admin', 'Đội nền tảng': 'Platform team', 'Kỹ sư tích hợp': 'Integration engineer', 'Bạn và kỹ sư': 'You and the engineer', 'Hãng': 'Maker', 'chưa rõ': 'unknown',
  // planner.py and server.py: checks, needs, plan and errors
  "Chốt thông tin còn thiếu": "Close the open questions",
  "Mọi mục bắt buộc đều có câu trả lời, kèm trang tài liệu.": "Every required item has an answer, with its document page.",
  "Kỹ sư đối chiếu lại từng lệnh sẽ dùng với trang tài liệu gốc.": "An engineer checks every command that will be used against its original page.",
  "Kết nối và đọc thử": "Connect and read",
  "Đọc được trạng thái thật từ thiết bị.": "The real state is read from the device.",
  "Đặt cổng không dây gần thiết bị và ghép đôi.": "Place the wireless gateway near the device and pair them.",
  "Tạo tài khoản riêng cho nền tảng, chỉ có quyền cần dùng.": "Create an account for the platform with only the rights it needs.",
  "Giữ thiết bị trong mạng tách riêng vì không có đăng nhập.": "Keep the device on a separate network because it has no login.",
  "Viết phần tích hợp": "Write the integration",
  "Mỗi chức năng của nền tảng gọi đúng một lệnh của thiết bị.": "Each platform function calls exactly one device command.",
  "Chọn hoặc viết driver khi đã biết giao thức.": "Choose or write a driver once the protocol is known.",
  "Viết bộ mã hóa và giải mã bản tin, kiểm tra bằng bản tin mẫu của hãng.": "Write the message encoder and decoder, and check them with the maker's sample message.",
  "Chọn loại thiết bị, rồi nối từng chức năng với lệnh của thiết bị.": "Choose the device type, then connect each function to a device command.",
  "Đổi giá trị về đơn vị chung của nền tảng, từ chối giá trị ngoài khoảng cho phép.": "Convert values to the platform's units and refuse values out of range.",
  "Kiểm thử": "Test",
  "Lệnh đúng thì chạy, tình huống xấu thì dừng an toàn.": "Correct commands work, and bad situations end in a safe stop.",
  "Chạy với bộ mô phỏng hoặc bản tin ghi sẵn trước.": "Run with a simulator or recorded messages first.",
  "Thử trên thiết bị thật: đọc trước, ghi sau, mỗi lần một lệnh.": "Test on a real device: read first, write later, one command at a time.",
  "Thử tình huống xấu: rút mạng, sai mật khẩu, thiết bị trả lỗi, trả lời chậm.": "Test bad situations: network unplugged, wrong password, device errors, slow answers.",
  "Thử dừng khẩn cấp và mất kết nối khi có người đứng cạnh.": "Test the emergency stop and a lost connection with someone standing by.",
  "Đưa vào dùng": "Put into use",
  "Người dùng thêm được thiết bị mà không cần viết mã.": "Users can add the device without writing code.",
  "Đóng gói thành plugin có phiên bản, ghi rõ firmware đã thử.": "Package it as a versioned plugin and state the tested firmware.",
  "Phân quyền: ai được xem, ai được điều khiển. Ghi nhật ký mọi lệnh.": "Set who may view and who may control. Log every command.",
  "Theo dõi kết nối và báo khi thiết bị mất liên lạc.": "Watch the connection and report when the device is lost.",
  "Chưa tìm thấy lệnh": "Command not found",
  "Kỹ sư xác nhận đúng lệnh": "An engineer confirms the command",
  "Chưa rõ thiết bị làm gì khi mất kết nối": "It is unclear what the device does when the connection is lost",
  "Chưa có thiết bị mẫu hoặc bộ mô phỏng": "No sample device or simulator yet",
  "Một thiết bị thật để thử": "A real device for testing",
  "Để riêng cho việc thử, không phải máy đang chạy thật.": "Kept for testing, not one in live use.",
  "Đường mạng tới thiết bị": "A network path to the device",
  "Máy chủ MQTT (broker)": "An MQTT broker",
  "Thiết bị và nền tảng cùng kết nối vào đây.": "The device and the platform both connect to it.",
  "Tài khoản hoặc khóa truy cập": "An account or access key",
  "Mạng tách riêng": "A separate network",
  "Tài liệu nói thiết bị không cần đăng nhập, nên ai vào được mạng cũng điều khiển được.": "The documents say no login is needed, so anyone on the network could control the device.",
  "Chỗ thử an toàn và người đứng cạnh": "A safe test area with someone standing by",
  "Có cách ngắt điện bằng tay trong lúc thử lệnh.": "With a way to cut the power by hand while commands are tested.",
  "Cần địa chỉ và cổng để kết nối và mở tường lửa.": "The address and port are needed to connect and to open the firewall.",
  "Không thấy số cổng mạng": "No port number found",
  "địa chỉ tùy mạng": "address set by the network",
  "Sai một thông số là hai bên không đọc được nhau.": "One wrong setting and the two sides cannot read each other.",
  "Phải biết trước để xin tài khoản và giữ thiết bị an toàn.": "It must be known early, to request an account and keep the device safe.",
  "Không thấy nói cách đăng nhập": "No login method found",
  "Đây là phần chính của việc tích hợp. Không có thì không làm được.": "This is the core of the integration. Without it nothing can be done.",
  "Không thấy lệnh, API hoặc bảng thanh ghi nào": "No commands, API or register map found",
  "Chỉ thấy một lệnh": "Only one command found",
  "Lệnh có mô tả tham số, chưa có bảng kiểu dữ liệu": "Commands describe their parameters, but there is no table of data types",
  "Chưa thấy đơn vị của các giá trị": "No units found for the values",
  "Chưa thấy bảng kiểu dữ liệu": "No table of data types found",
  "Hiểu sai đơn vị sẽ đọc sai hoặc ra lệnh sai.": "A wrong unit leads to wrong readings or wrong commands.",
  "Lệnh dạng văn bản": "Text commands",
  "Giao thức riêng của hãng: thiếu một byte là thiết bị bỏ qua lệnh.": "The maker's own protocol: with one byte missing, the device ignores the command.",
  "Cấu trúc khung, thứ tự byte và cách tính mã kiểm tra lỗi? Xin một bản tin mẫu đã mã hóa.": "What are the frame layout, byte order and checksum method? Ask for one encoded sample message.",
  "Để biết khi nào thiết bị hỏng hay mất kết nối.": "To know when the device fails or the connection is lost.",
  "Danh sách mã lỗi? Được gửi lệnh nhanh tới đâu, bao lâu không trả lời thì coi là mất kết nối?": "What are the error codes? How fast may commands be sent, and after how long without an answer is the connection lost?",
  "Thiết bị này có thể gây tai nạn hoặc hư hỏng.": "This device can cause an accident or damage.",
  "Bạn có thiết bị thật để thử": "You have a real device to test with",
  "Tài liệu có nhắc tới bộ mô phỏng hoặc máy chủ thử": "The documents mention a simulator or test server",
  "Có mã mẫu hoặc SDK": "Sample code or an SDK exists",
  "Không thử được thì không biết chạy đúng hay chưa.": "Without a test nobody knows whether it works.",
  "Chưa biết giao thức nên chưa đối chiếu được": "The protocol is unknown, so it cannot be compared",
  "Driver có sẵn thì chỉ cần cấu hình.": "With an existing driver only settings are needed.",
  "Đủ chức năng của loại thiết bị": "Covers the functions of its device type",
  "Chưa chọn loại thiết bị nên chưa đối chiếu được chức năng": "No device type chosen, so functions cannot be compared",
  "Mỗi loại thiết bị có danh sách chức năng riêng.": "Each device type has its own list of functions.",
  "Thiết bị này thuộc loại nào? Chọn trong phần Sửa thông tin.": "What type of device is it? Choose it under Edit details.",
  "Đây là những gì nền tảng cần để hiện nút điều khiển.": "This is what the platform needs to show controls.",
  "Chưa rõ tên": "Name unclear",
  "chờ thông tin": "waiting for information",
  "Cổng mạng phải là số từ 1 đến 65535.": "The port must be a number from 1 to 65535.",
  "Loại thiết bị hoặc giao thức không có trong danh sách.": "The device type or protocol is not in the list.",
  "Chỉ mở được trên máy này.": "This opens on this computer only.",
  "Yêu cầu không đến từ trang Device Hub.": "The request did not come from the Device Hub page.",
  "Không tìm thấy.": "Not found.",
  "Hãy thêm ít nhất một tài liệu hoặc dán nội dung.": "Add at least one document or paste text.",
  "Dữ liệu gửi lên không đúng.": "The data sent is not valid.",
  "Giao thức không có trong danh sách.": "The protocol is not in the list.",
  "Dự án đã có quá nhiều tài liệu.": "This device already has too many documents.",
  "Tài liệu chưa đọc xong.": "The documents are still being read.",
  "Có lỗi khi đọc tài liệu. Hãy thử lại.": "Something went wrong while reading. Try again.",
  "Bộ đọc tài liệu chưa chạy. Hãy chạy ./run.sh rồi bấm Đọc lại.": "The document reader is not running. Run ./run.sh, then press Read again.",
};
const list = (text) => text.replace(/ và (\d+) mục khác$/, ' and $1 more').split(', ').map(tr).join(', ');
const PATTERNS = [
  [/^(.+) \| Device Hub$/, a => `${tr(a)} | Device Hub`],
  [/^(.+), trang (\d+)$/, (a, n) => `${a}, page ${n}`], [/^(.+), dòng (\d+)$/, (a, n) => `${a}, line ${n}`],
  [/^\+(\d+) điểm, (\d+) thiết bị$/, (g, n) => `+${g} points, ${n} ${n === '1' ? 'device' : 'devices'}`],
  [/^Nhìn chung (\d+) thiết bị đã đọc\. Đây là gợi ý, không có lệnh nào được gửi đi\.$/, n => `A look across the ${n} devices read so far. These are suggestions; no command is sent.`],
  [/^Cần driver trước: (.+)\.$/, a => `Drivers needed first: ${list(a)}.`],
  [/^· (.+)$/, a => `· ${tr(a)}`], [/^(.+) \(cần xác nhận\)$/, a => `${a} (to confirm)`],
  [/^([\d.]+) \/ ([\d.]+) điểm$/, (a, b) => `${a} / ${b} points`],
  [/^Xem tất cả (\d+) mục thiếu$/, n => `See all ${n} missing items`], [/^Thiếu và cần \((\d+)\)$/, n => `Missing and needed (${n})`], [/^(Lệnh|Dữ liệu) \((\d+)\)$/, (a, n) => `${a === 'Lệnh' ? 'Commands' : 'Data'} (${n})`],
  [/^(.+)\. Điều khiển qua (.+)\.$/, (a, p) => `${list(a)}. Controlled over ${tr(p)}.`], [/^(.+)\. Chưa rõ giao thức\.$/, a => `${list(a)}. Protocol unknown.`],
  [/^Điểm bị giới hạn: (.+)\. Nếu không có giới hạn này: (\d+%)\.$/, (a, n) => `Score capped: ${tr(a)}. Without the cap: ${n}.`],
  [/^Tài liệu đủ tới đâu: (.+)$/, a => `How complete the documents are: ${a}`], [/^Nền tảng sẵn tới đâu: (.+)$/, a => `How ready the platform is: ${a}`], [/^(Tài liệu đủ|Nền tảng sẵn) (\d+%)$/, (a, n) => `${tr(a)} ${n}`],
  [/^Hỏi hãng: (.+)$/, a => `Ask the maker: ${tr(a)}`], [/^Câu trả lời: (.+)$/, a => `Answer: ${tr(a)}`], [/^Đã lưu\. Điểm: (.+)$/, a => `Saved. Score: ${a}`], [/^Đã thêm (.+)\. Bấm Phân tích\.$/, a => `Added ${a}. Press Analyse.`],
  [/^Lệnh nào dùng để: (.+)\?$/, a => `Which commands do these: ${list(a)}?`], [/^Đủ chức năng của loại (.+)$/, a => `Covers the functions of a ${tr(a).toLowerCase()}`],
  // insights.py: things to double-check
  [/^Bạn chọn (.+), nhưng tài liệu chỉ nhắc (.+)\.$/, (a, b) => `You chose ${tr(a)}, but the documents only mention ${list(b)}.`],
  [/^Bạn nhập cổng (\d+), nhưng tài liệu ghi (.+)\.$/, (a, b) => `You entered port ${a}, but the documents say ${list(b)}.`],
  [/^Tài liệu ghi nhiều cổng mạng: (.+)\. Hãy chọn cổng dùng để điều khiển trong phần Sửa thông tin\.$/, a => `The documents name several network ports: ${list(a)}. Choose the control port under Edit details.`],
  [/^Có thể là (.+), cũng có thể là (.+)\. Nếu nhận sai, hãy chọn lại loại trong phần Sửa thông tin\.$/, (a, b) => `It could be a ${tr(a).toLowerCase()} or a ${tr(b).toLowerCase()}. If the type is wrong, change it under Edit details.`],
  [/^Địa chỉ (\S+) có (\d+) tên khác nhau: (.+)\. Một trong số đó có thể bị đọc sai\.$/, (a, n, b) => `Address ${a} has ${n} different names: ${list(b)}. One of them may have been misread.`],
  [/^Chưa chắc đã chọn đúng lệnh cho: (.+)\.$/, a => `Not sure the right command was chosen for: ${a.split('; ').map(x => x.replace(/^(.+?) \((.*)\)$/, (_, n, c) => `${tr(n)} (${c})`)).join('; ')}.`],
  // planner.py: sentences with values inside
  [/^(\d+)\. (.+)$/, (n, a) => `${n}. ${tr(a)}`], [/^Xong khi: (.+)$/, a => `Done when: ${tr(a)}`], [/^! Đang chờ: (.+)$/, a => `! Waiting for: ${list(a)}`],
  [/^Nối thiết bị qua bộ chuyển đổi và đặt đúng thông số cổng: (.+)\.$/, a => `Connect the device through the adapter and set the port: ${list(a)}.`], [/^Mở đường mạng tới thiết bị: (.+)\.$/, a => `Open the network path to the device: ${list(a)}.`],
  [/^Đọc thử một giá trị, chưa gửi lệnh điều khiển(?:: (.+))?\.$/, a => `Read one value; send no control command yet${a ? `: ${a}` : ''}.`],
  [/^Cấu hình driver có sẵn (\S+) cho (.+)\.$/, (d, p) => `Configure the existing driver ${d} for ${tr(p)}.`], [/^Dùng lại phần kết nối (\S+), viết thêm phần (.+) cho thiết bị này\.$/, (d, p) => `Reuse the ${d} connection and write the part for ${tr(p)}.`], [/^Viết driver mới cho (.+)\.$/, p => `Write a new driver for ${tr(p)}.`],
  [/^Nối chức năng “(.+)” với (.+)\.$/, (a, c) => `Connect “${tr(a)}” to ${c}.`], [/^Nối chức năng “(.+)”\.$/, a => `Connect “${tr(a)}”.`],
  [/^Có lệnh dừng: (.+)$/, a => `Has a stop command: ${a}`], [/^Để nền tảng nói chuyện được qua (.+)\.$/, p => `So the platform can talk over ${tr(p)}.`],
  [/^Máy chạy nền tảng phải tới được thiết bị(?: ở cổng (\d+))?\. Nên để thiết bị ở mạng riêng\.$/, p => `The platform's computer must reach the device${p ? ` on port ${p}` : ''}. Keep the device on its own network.`],
  [/^Loại: (.+)\. Lưu trong kho bí mật, đừng ghi vào tài liệu hay trang này\.$/, a => `Type: ${list(a)}. Keep it in a secret store, not in a document or on this page.`],
  [/^(.+), loại: (.+)$/, (a, k) => `${tr(a)}, type: ${tr(k)}`], [/^Bạn đã nhập: (.+)$/, a => `You entered: ${tr(a)}`],
  [/^(\d+) lệnh: (.+)$/, (n, a) => `${n} ${n === '1' ? 'command' : 'commands'}: ${list(a)}`], [/^(\d+) trường có kiểu, (\d+) có đơn vị$/, (a, b) => `${a} fields with a type, ${b} with a unit`],
  [/^(\d+\/\d+) chức năng bắt buộc: (.+)$/, (n, a) => `${n} required functions: ${list(a)}`], [/^Không tìm thấy lệnh cho: (.*)$/, a => `No command found for: ${list(a)}`],
  [/^Dùng lại driver (\S+)$/, d => `Reuses the ${d} driver`], [/^Dùng lại phần kết nối của (\S+), viết thêm phần riêng cho thiết bị$/, d => `Reuses the ${d} connection; a part for this device must be written`], [/^Nền tảng chưa có driver (.+)$/, p => `The platform has no driver for ${tr(p)}`],
  [/^Không đọc được trang (.+): trang là ảnh chụp\.$/, a => `Cannot read page ${a}: it is a picture.`], [/^(.+) có trang là ảnh chụp\. Bảng trong ảnh dễ bị đọc sót, hãy xin bản PDF gốc nếu có\.$/, a => `${a} has scanned pages. Tables in pictures are easily missed; ask for the original PDF if there is one.`],
  [/^Tổng dung lượng tối đa (\d+) MB mỗi lần tải\.$/, n => `At most ${n} MB per upload.`], [/^Mỗi lần tối đa (\d+) tệp\.$/, n => `At most ${n} files at a time.`], [/^Xóa “(.+)” và các tài liệu đã tải lên\?$/, a => `Delete “${a}” and its uploaded documents?`],
  [/^Chưa thấy (.+)$/, a => `Not found: ${list(a)}`], [/^Có (.+)$/, a => `Has ${list(a)}`], [/^Thiếu (.+)$/, a => `Missing: ${list(a)}`],
  [/^(\S+), (.+) và (\d+) mục khác$/, (a, b, n) => `${a}, ${list(b)} and ${n} more`],
];

const words = new Map(Object.entries(EXACT).map(([vi, en]) => [vi.toLowerCase(), en]));
/** Text with no translation is returned as it is, so nothing is ever hidden. */
function tr(text) {
  const [, before, core, after] = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
  let en = words.get(core.toLowerCase());
  if (en !== undefined && core[0] !== core[0].toUpperCase()) en = en[0].toLowerCase() + en.slice(1);
  if (en === undefined) for (const [find, make] of PATTERNS) {
    const m = find.exec(core);
    if (m) { en = make(...m.slice(1)); break; }
  }
  return en === undefined ? text : before + en + after;
}

function apply(node) {
  if (node.nodeType === Node.TEXT_NODE) {
    const en = tr(node.data);
    if (en !== node.data) node.data = en;
  } else if (node.nodeType === Node.ELEMENT_NODE) {
    for (const name of ['title', 'aria-label', 'placeholder', 'alt']) {
      const value = node.getAttribute(name), en = value && tr(value);
      if (en && en !== value) node.setAttribute(name, en);
    }
    node.childNodes.forEach(apply);
  }
}

const asked = new URLSearchParams(location.search).get('lang');
if (asked) localStorage.setItem('lang', asked);
if ((asked ?? localStorage.getItem('lang')) === 'en') {
  document.documentElement.lang = 'en';
  const ask = window.confirm.bind(window);
  window.confirm = text => ask(tr(text));
  apply(document.documentElement);
  new MutationObserver(changes => changes.forEach(c => (c.type === 'childList' ? c.addedNodes.forEach(apply) : apply(c.target))))
    .observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['title', 'aria-label', 'placeholder', 'alt'] });
}
