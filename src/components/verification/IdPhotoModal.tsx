"use client";

import React, { useState } from "react";
import { Modal } from "antd";

interface IdPhotoModalProps {
  isOpen: boolean;
  onClose: () => void;
  imageSrc?: string;
  title?: string;
}

export default function IdPhotoModal({
  isOpen,
  onClose,
  imageSrc = "/images/nidfront.png",
}: IdPhotoModalProps) {
  const [rotation, setRotation] = useState(0);
  const [flipH, setFlipH] = useState(false);
  const [flipV, setFlipV] = useState(false);
  const [zoom, setZoom] = useState(1);

  const resetTransforms = () => {
    setRotation(0);
    setFlipH(false);
    setFlipV(false);
    setZoom(1);
  };

  const handleClose = () => {
    resetTransforms();
    onClose();
  };

  const isVertical = Math.abs(rotation % 180) === 90;
  const effectiveZoom = isVertical ? zoom * 0.7 : zoom;

  return (
    <Modal
      open={isOpen}
      onCancel={handleClose}
      footer={null}
      centered
      width={640}
      closeIcon={false}
      styles={{
        content: {
          backgroundColor: "#021424",
          border: "1px solid #0a3452",
          borderRadius: "15px",
          padding: "",
          boxShadow: "0 20px 50px rgba(0,0,0,0.8)",
          overflow: "visible",
        },
        body: {
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          overflow: "visible",
        },
      }}
    >
      <div className="w-full flex items-center justify-center min-h-[350px] overflow-visible">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={imageSrc}
          alt="ID Document"
          className="w-full max-w-[460px] h-auto object-contain rounded-[16px] shadow-2xl border border-slate-700/60 transition-transform duration-300 ease-out"
          style={{
            transform: `scale(${effectiveZoom}) rotate(${rotation}deg) scaleX(${flipH ? -1 : 1}) scaleY(${flipV ? -1 : 1})`,
          }}
        />
      </div>

      <div className="mt-4 bg-[#082238] border border-slate-700/80 rounded-full px-6 py-2.5 flex items-center gap-6 shadow-2xl z-50 ">
        <button
          type="button"
          onClick={() => setRotation((r) => r - 90)}
          title="Rotate Left"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /><path d="M3 3v5h5" /></svg>
        </button>
        <button
          type="button"
          onClick={() => setRotation((r) => r + 90)}
          title="Rotate Right"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 12a9 9 0 1 1-9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" /><path d="M21 3v5h-5" /></svg>
        </button>
        <button
          type="button"
          onClick={() => setFlipH((f) => !f)}
          title="Flip Horizontal"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M17 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V5a2 2 0 0 0-2-2z" /><line x1="12" y1="3" x2="12" y2="21" /></svg>
        </button>
        <button
          type="button"
          onClick={() => setFlipV((f) => !f)}
          title="Flip Vertical"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 17V7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /><line x1="3" y1="12" x2="21" y2="12" /></svg>
        </button>
        <button
          type="button"
          onClick={() => setZoom((z) => Math.min(3, z + 0.25))}
          title="Zoom In"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" /><line x1="11" y1="8" x2="11" y2="14" /><line x1="8" y1="11" x2="14" y2="11" /></svg>
        </button>
        <button
          type="button"
          onClick={() => setZoom((z) => Math.max(0.4, z - 0.25))}
          title="Zoom Out"
          className="text-slate-300 hover:text-primary-lime transition-colors cursor-pointer p-1"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8" /><line x1="8" y1="11" x2="14" y2="11" /></svg>
        </button>
      </div>
    </Modal>
  );
}
