import "./style.css";
export const metadata = { title: "AeroTwin AI | Airfield operations" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
