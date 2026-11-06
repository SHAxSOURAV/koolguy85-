import type { ThemeConfig } from "antd";

export const darkThemeConfig: ThemeConfig = {
  token: {
    colorPrimary: "#7ac925",
    colorBgBase: "#020d18",
    colorBgContainer: "#021424",
    colorBgElevated: "#021424",
    colorBorder: "#0a3452",
    colorTextBase: "#ffffff",
    colorTextHeading: "#ffffff",
    colorTextSecondary: "#94a3b8",
    fontFamily: "var(--font-nunito), sans-serif",
    borderRadius: 12,
    boxShadow: "none",
  },
  components: {
    Button: {
      colorBgContainer: "transparent",
      colorBorder: "#082842",
    },
    Input: {
      colorBgContainer: "#021424",
      colorBorder: "#0a3452",
      colorText: "#ffffff",
      colorTextPlaceholder: "#64748b",
      paddingBlock: 10,
    },
    Select: {
      colorBgContainer: "#021424",
      colorBorder: "#0a3452",
      colorText: "#ffffff",
      optionSelectedBg: "#0c4728",
      optionSelectedColor: "#2ce67a",
      optionActiveBg: "#082842",
      selectorBg: "#021424",
    },
    Modal: {
      contentBg: "#041c2e",
      headerBg: "#041c2e",
    },
    Card: {
      colorBgContainer: "#041c2e",
      colorBorder: "#082842",
    },
    Tooltip: {
      // Antd paints tooltips light by default; these two alias tokens are what
      // the arrow and the bubble both read from, so overriding here covers
      // every Tooltip in the app at once.
      colorBgSpotlight: "#041c2e",
      colorTextLightSolid: "#e2e8f0",
    },
  },
};
