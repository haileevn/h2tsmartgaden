# Website và PWA

Next.js App Router, TypeScript, Tailwind, Button theo shadcn conventions, TanStack Query và Recharts. Giao diện tiếng Việt, desktop sidebar, mobile bottom navigation và light/dark toggle. Dashboard lấy dữ liệu API, không seed mock data.

Manifest và icon SVG đã có. Service worker chỉ cache icon công khai, không cache API hoặc dữ liệu cá nhân. WebSocket invalidates query, polling 5 giây làm fallback. Offline UI vẫn cần bổ sung trạng thái cache/network và push subscriptions.

Playwright kiểm tra đăng ký, tạo nhà/khu vực/cây, desktop/mobile, không tràn ngang, sai mật khẩu và CSRF Origin. Khả năng cài PWA trên iPhone/Android thật và Web Push chưa được xác minh.
