import { Footer } from "@/components/footer";
import { Nav } from "@/components/nav";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Nav />
      <main className="pb-20">{children}</main>
      <Footer />
    </>
  );
}
