"use client";

import React, { useState } from "react";

export default function PostMediaGallery() {
  const [selectedImage, setSelectedImage] = useState(0);

  const images = [
    "https://img.freepik.com/free-photo/man-fishing-on-lake_23-2148154569.jpg",
    "https://img.freepik.com/free-photo/silhouettes-fishermen-fog-lake_146671-19363.jpg",
    "https://img.freepik.com/free-photo/fishing-rod-lake-sunset_1150-17688.jpg",
    "https://img.freepik.com/free-photo/close-up-fishing-reel_1150-13786.jpg",
  ];

  return (
    <div className="space-y-4 mb-6">
      <div className="w-full h-64 sm:h-80 max-w-xl rounded-2xl overflow-hidden bg-[#041c2e] border border-dark-borderLight relative flex items-center justify-center ">
        <div className="absolute inset-0 bg-gradient-to-t from-[#020d18] via-transparent to-transparent z-10" />
        <img 
          src={images[selectedImage]} 
          alt="Post Media" 
          className="w-full h-full object-cover z-0"
        />
      </div>

      <div className="flex items-center gap-3">
        {images.map((img, idx) => (
          <button
            key={idx}
            onClick={() => setSelectedImage(idx)}
            className={`w-16 h-14 sm:w-20 sm:h-16 rounded-xl bg-[#041c2e] border transition-all flex items-center justify-center overflow-hidden ${
              selectedImage === idx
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
    </div>
  );
}
