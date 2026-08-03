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
    <div className="overflow-hidden rounded-[13px] border border-white/20 p-4">
      <div className="border-b border-white/20 px-4 py-3.5">
        <h1 className="mb-2 text-[22px] font-bold">Contact &amp; Support</h1>
        <p className="m-0 text-xs text-theme-muted">
          Send us your questions or concerns, and our team will get back to you.
        </p>
      </div>
      <Form
        className="p-4 [&_.ant-form-item]:!mb-3 [&_.ant-form-item-label]:!pb-[3px] [&_.ant-form-item-label_label]:!text-[13px] [&_.ant-form-item-label_label]:!text-white"
        form={form}
        layout="vertical"
        onFinish={submit}
        requiredMark={false}
      >
        <div className="grid grid-cols-2 gap-4 max-[600px]:grid-cols-1">
          <Form.Item
            label="Full Name"
            name="name"
            rules={[{ required: true, message: "Please enter your name" }]}
          >
            <Input
              className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white placeholder:!text-[#bac8d2]"
              placeholder="Enter Full Name"
            />
          </Form.Item>
          <Form.Item
            label="Email Address"
            name="email"
            rules={[{ required: true, type: "email", message: "Enter a valid email" }]}
          >
            <Input
              className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white placeholder:!text-[#bac8d2]"
              placeholder="Enter Email Address"
            />
          </Form.Item>
        </div>
        <Form.Item
          label="Contact Topic"
          name="topic"
          rules={[{ required: true, message: "Please add a topic" }]}
        >
          <Input
            className="!h-[45px] !border-white/20 !bg-surface !px-3.5 !text-white placeholder:!text-[#bac8d2]"
            placeholder="Enter the topic of your inquiry"
          />
        </Form.Item>
        <Form.Item
          label="Message"
          name="message"
          rules={[{ required: true, message: "Please enter your message" }]}
        >
          <Input.TextArea
            className="!h-[110px] !resize-y !border-white/20 !bg-surface !px-3.5 !pt-[13px] !text-white placeholder:!text-[#bac8d2]"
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
