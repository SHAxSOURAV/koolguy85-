"use client";

import React, { useCallback, useEffect } from "react";
import { EditorContent, useEditor, type Editor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import TextAlign from "@tiptap/extension-text-align";

interface RichTextEditorProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  /** Renders the document without the toolbar and without editing affordances. */
  readOnly?: boolean;
  minHeightClass?: string;
}

type ToolbarButton = {
  key: string;
  label: React.ReactNode;
  title: string;
  isActive: (editor: Editor) => boolean;
  run: (editor: Editor) => void;
};

const TOOLBAR_GROUPS: ToolbarButton[][] = [
  [
    {
      key: "h1",
      label: "H1",
      title: "Heading 1",
      isActive: (e) => e.isActive("heading", { level: 1 }),
      run: (e) => e.chain().focus().toggleHeading({ level: 1 }).run(),
    },
    {
      key: "h2",
      label: "H2",
      title: "Heading 2",
      isActive: (e) => e.isActive("heading", { level: 2 }),
      run: (e) => e.chain().focus().toggleHeading({ level: 2 }).run(),
    },
    {
      key: "h3",
      label: "H3",
      title: "Heading 3",
      isActive: (e) => e.isActive("heading", { level: 3 }),
      run: (e) => e.chain().focus().toggleHeading({ level: 3 }).run(),
    },
    {
      key: "paragraph",
      label: "P",
      title: "Paragraph",
      isActive: (e) => e.isActive("paragraph"),
      run: (e) => e.chain().focus().setParagraph().run(),
    },
  ],
  [
    {
      key: "bold",
      label: <strong>B</strong>,
      title: "Bold",
      isActive: (e) => e.isActive("bold"),
      run: (e) => e.chain().focus().toggleBold().run(),
    },
    {
      key: "italic",
      label: <em>I</em>,
      title: "Italic",
      isActive: (e) => e.isActive("italic"),
      run: (e) => e.chain().focus().toggleItalic().run(),
    },
    {
      key: "underline",
      label: <span className="underline">U</span>,
      title: "Underline",
      isActive: (e) => e.isActive("underline"),
      run: (e) => e.chain().focus().toggleUnderline().run(),
    },
    {
      key: "strike",
      label: <span className="line-through">S</span>,
      title: "Strikethrough",
      isActive: (e) => e.isActive("strike"),
      run: (e) => e.chain().focus().toggleStrike().run(),
    },
  ],
  [
    {
      key: "bulletList",
      label: "• List",
      title: "Bullet list",
      isActive: (e) => e.isActive("bulletList"),
      run: (e) => e.chain().focus().toggleBulletList().run(),
    },
    {
      key: "orderedList",
      label: "1. List",
      title: "Numbered list",
      isActive: (e) => e.isActive("orderedList"),
      run: (e) => e.chain().focus().toggleOrderedList().run(),
    },
    {
      key: "blockquote",
      label: "❝",
      title: "Quote",
      isActive: (e) => e.isActive("blockquote"),
      run: (e) => e.chain().focus().toggleBlockquote().run(),
    },
  ],
  [
    {
      key: "alignLeft",
      label: "⯇",
      title: "Align left",
      isActive: (e) => e.isActive({ textAlign: "left" }),
      run: (e) => e.chain().focus().setTextAlign("left").run(),
    },
    {
      key: "alignCenter",
      label: "≡",
      title: "Align center",
      isActive: (e) => e.isActive({ textAlign: "center" }),
      run: (e) => e.chain().focus().setTextAlign("center").run(),
    },
    {
      key: "alignRight",
      label: "⯈",
      title: "Align right",
      isActive: (e) => e.isActive({ textAlign: "right" }),
      run: (e) => e.chain().focus().setTextAlign("right").run(),
    },
  ],
];

export default function RichTextEditor({
  value,
  onChange,
  placeholder = "Start writing…",
  readOnly = false,
  minHeightClass = "min-h-[320px]",
}: RichTextEditorProps) {
  const editor = useEditor({
    // The editor is client-only; rendering it during SSR causes a hydration mismatch.
    immediatelyRender: false,
    editable: !readOnly,
    extensions: [
      StarterKit.configure({
        link: {
          openOnClick: false,
          HTMLAttributes: { rel: "noopener noreferrer", target: "_blank" },
        },
      }),
      TextAlign.configure({ types: ["heading", "paragraph"] }),
      Placeholder.configure({ placeholder }),
    ],
    content: value,
    onUpdate: ({ editor: instance }) => {
      const html = instance.getHTML();
      // Tiptap represents "empty" as <p></p>; normalise so required checks work.
      onChange(instance.isEmpty ? "" : html);
    },
    editorProps: {
      attributes: {
        class: `tiptap-content ${minHeightClass} w-full px-4 py-3 outline-none`,
      },
    },
  });

  // Keep the editor in sync when the value arrives from the API after mount.
  useEffect(() => {
    if (!editor) return;
    const incoming = value || "";
    if (incoming === editor.getHTML()) return;
    if (editor.isFocused) return; // never fight the user mid-typing
    editor.commands.setContent(incoming, { emitUpdate: false });
  }, [editor, value]);

  useEffect(() => {
    editor?.setEditable(!readOnly);
  }, [editor, readOnly]);

  const setLink = useCallback(() => {
    if (!editor) return;
    const previous = editor.getAttributes("link").href as string | undefined;
    const url = window.prompt("Link URL", previous ?? "https://");

    if (url === null) return;
    if (url === "") {
      editor.chain().focus().extendMarkRange("link").unsetLink().run();
      return;
    }
    editor.chain().focus().extendMarkRange("link").setLink({ href: url }).run();
  }, [editor]);

  if (!editor) {
    return (
      <div
        className={`w-full rounded-xl border border-[#0a3452] bg-[#021424] ${minHeightClass} animate-pulse`}
        aria-busy="true"
      />
    );
  }

  if (readOnly) {
    return (
      <div className="w-full rounded-xl border border-[#0a3452] bg-[#021424]">
        <EditorContent editor={editor} />
      </div>
    );
  }

  return (
    <div className="w-full rounded-xl border border-[#0a3452] bg-[#021424] transition-colors focus-within:border-primary-lime overflow-hidden">
      <div className="flex flex-wrap items-center gap-1 border-b border-[#0a3452] bg-[#020d18] px-2 py-2">
        {TOOLBAR_GROUPS.map((group, groupIndex) => (
          <React.Fragment key={groupIndex}>
            {groupIndex > 0 && <span className="mx-1 h-5 w-px bg-[#0a3452]" />}
            {group.map((button) => {
              const active = button.isActive(editor);
              return (
                <button
                  key={button.key}
                  type="button"
                  title={button.title}
                  aria-pressed={active}
                  onClick={() => button.run(editor)}
                  className={`min-w-[32px] h-8 px-2 rounded-lg text-xs font-bold transition-colors ${
                    active
                      ? "bg-primary-lime text-[#020d18]"
                      : "text-slate-300 hover:bg-[#082842] hover:text-white"
                  }`}
                >
                  {button.label}
                </button>
              );
            })}
          </React.Fragment>
        ))}

        <span className="mx-1 h-5 w-px bg-[#0a3452]" />
        <button
          type="button"
          title="Insert or edit link"
          onClick={setLink}
          className={`h-8 px-2 rounded-lg text-xs font-bold transition-colors ${
            editor.isActive("link")
              ? "bg-primary-lime text-[#020d18]"
              : "text-slate-300 hover:bg-[#082842] hover:text-white"
          }`}
        >
          Link
        </button>
        <button
          type="button"
          title="Clear formatting"
          onClick={() => editor.chain().focus().unsetAllMarks().clearNodes().run()}
          className="h-8 px-2 rounded-lg text-xs font-bold text-slate-300 hover:bg-[#082842] hover:text-white transition-colors"
        >
          Clear
        </button>
      </div>

      <EditorContent editor={editor} />
    </div>
  );
}
