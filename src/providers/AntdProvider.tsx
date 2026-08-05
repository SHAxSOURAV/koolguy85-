"use client";

import React from "react";
import { AntdRegistry } from "@ant-design/nextjs-registry";
import { ConfigProvider } from "antd";
import { darkThemeConfig } from "@/constants/theme";

export default function AntdProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <AntdRegistry>
      <ConfigProvider theme={darkThemeConfig}>
        {children}
      </ConfigProvider>
    </AntdRegistry>
  );
}
