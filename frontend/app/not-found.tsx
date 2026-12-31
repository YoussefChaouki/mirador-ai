import Link from "next/link";
import { Footer } from "@/components/footer";
import { Message } from "@/components/message";
import { Nav } from "@/components/nav";

export default function NotFound() {
  return (
    <>
      <Nav />
      <main>
        <Message title="This page does not exist">
          <Link className="link font-semibold" href="/">Back to the home page</Link>
        </Message>
      </main>
      <Footer />
    </>
  );
}
