import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Strategy Arena — Your insight. Quantified. Ranked globally.",
  description: "Natural language trading strategies, backtested across global markets. A股, 美股, Crypto, 台股, 港股, 外匯.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased">{children}</body>
    </html>
  );
}
