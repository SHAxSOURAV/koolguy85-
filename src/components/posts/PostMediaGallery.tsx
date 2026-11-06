"use client";

import React, { useState } from "react";

interface PostMediaGalleryProps {
  images?: string[];
}

export default function PostMediaGallery({ images = [] }: PostMediaGalleryProps) {
  const [selectedImage, setSelectedImage] = useState(0);

  const displayImages =
    images && images.length > 0
      ? images
      : ["https://images.unsplash.com/photo-1544551763-46a013bb70d5?w=800&auto=format&fit=crop"];

  const activeIndex = selectedImage < displayImages.length ? selectedImage : 0;

  return (
    <div className="space-y-4 mb-6">
      <div className="w-full h-64 sm:h-80 max-w-xl rounded-2xl overflow-hidden bg-[#041c2e] border border-dark-borderLight relative flex items-center justify-center">
        <div className="absolute inset-0 bg-gradient-to-t from-[#020d18] via-transparent to-transparent z-10" />
        <img
          src={displayImages[activeIndex]}
          alt="Post Media"
          className="w-full h-full object-cover z-0"
        />
      </div>

      {displayImages.length > 1 && (
        <div className="flex items-center gap-3 overflow-x-auto pb-1">
          {displayImages.map((img, idx) => (
            <button
              key={idx}
              onClick={() => setSelectedImage(idx)}
              className={`w-16 h-14 sm:w-20 sm:h-16 rounded-xl bg-[#041c2e] border transition-all flex items-center justify-center overflow-hidden shrink-0 ${
                activeIndex === idx
                  ? "border-primary-lime scale-105"
                  : "border-dark-borderLight hover:border-slate-500"
              }`}
            >
              <img
                src={img}
                alt={`Thumbnail ${idx + 1}`}
                className="w-full h-full object-cover"
              />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
