import { ContactForm } from "@/components/ui/ContactForm";

export const metadata = { title: "Contact & Support | Marine Social Navigation" };

export default function ContactPage() {
  return (
    <section className="min-h-[724px] bg-[#001b2b] py-[118px] text-white max-[600px]:py-[60px]">
      <div className="container mx-auto px-6 max-[600px]:px-3.5">
        <ContactForm />
      </div>
    </section>
  );
}
