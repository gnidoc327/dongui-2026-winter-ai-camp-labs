import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "공장 에너지 대시보드",
  description: "동의대 동계 AI 교육 4일차 3계층 서비스 템플릿",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}
