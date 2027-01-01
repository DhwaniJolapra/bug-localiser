import "./globals.css";
export const metadata = { title: "Bug Localiser" };
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body className="font-sans text-sm">{children}</body></html>;
}
