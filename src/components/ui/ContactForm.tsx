"use client";

import { Form, Input, message } from "antd";
import { CustomButton } from "@/components/ui/CustomButton";

export function ContactForm() {
  const [form] = Form.useForm();
  const submit = () => {
    message.success("Thanks! Your message has been received.");
    form.resetFields();
  };
  return (
    <div className="overflow-hidden rounded-[13px] border border-white/20 p-6 max-[600px]:p-4 font-sans text-left">
      <div className="border-b border-white/20 pb-4 mb-5 text-left">
        <h1 className="mb-2 text-[22px] font-bold text-white font-sans text-left">Contact &amp; Support</h1>
        <p className="m-0 text-xs text-theme-muted font-sans text-left">
          Send us your questions or concerns, and our team will get back to you.
        </p>
      </div>
      <Form
        className="m-0 p-0 font-sans text-left [&_.ant-form-item]:!mb-3 [&_.ant-form-item-label]:!pb-[3px] [&_.ant-form-item-label_label]:!text-[13px] [&_.ant-form-item-label_label]:!text-white [&_.ant-form-item-label_label]:!font-sans [&_input]:!font-sans [&_textarea]:!font-sans [&_input::placeholder]:!font-sans [&_textarea::placeholder]:!font-sans"
        form={form}
        layout="vertical"
        onFinish={submit}
        requiredMark={false}
      >
        <div className="grid grid-cols-2 gap-4 max-[600px]:grid-cols-1">
          <Form.Item
            label={<span className="font-sans text-white">Full Name</span>}
            name="name"
            rules={[{ required: true, message: "Please enter your name" }]}
          >
            <Input
              className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white !font-sans placeholder:!text-[#bac8d2] placeholder:!font-sans"
              placeholder="Enter Full Name"
            />
          </Form.Item>
          <Form.Item
            label={<span className="font-sans text-white">Email Address</span>}
            name="email"
            rules={[{ required: true, type: "email", message: "Enter a valid email" }]}
          >
            <Input
              className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white !font-sans placeholder:!text-[#bac8d2] placeholder:!font-sans"
              placeholder="Enter Email Address"
            />
          </Form.Item>
        </div>
        <Form.Item
          label={<span className="font-sans text-white">Contact Topic</span>}
          name="topic"
          rules={[{ required: true, message: "Please add a topic" }]}
        >
          <Input
            className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white !font-sans placeholder:!text-[#bac8d2] placeholder:!font-sans"
            placeholder="Enter the topic of your inquiry"
          />
        </Form.Item>
        <Form.Item
          label={<span className="font-sans text-white">Message</span>}
          name="message"
          rules={[{ required: true, message: "Please enter your message" }]}
        >
          <Input.TextArea
            className="!h-[110px] !resize-y !border-white/20 !bg-surface !px-3.5 !pt-[13px] !text-white !font-sans placeholder:!text-[#bac8d2] placeholder:!font-sans"
            rows={4}
            placeholder="Please provide as much detail as possible so we can assist you quickly."
          />
        </Form.Item>
        <CustomButton
          type="submit"
          variant="gradient"
          icon={<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" /></svg>}
        >
          Send Message
        </CustomButton>
      </Form>
    </div>
  );
}
