"use client";

import React, { useState } from "react";
import NotificationItem from "@/components/notifications/NotificationItem";
import CustomButton from "@/components/common/CustomButton";
import { MOCK_NOTIFICATIONS } from "@/constants/mockData";
import { useRouter } from "next/navigation";
import { BackArrowIcon } from "@/components/icons/ActionIcons";

export default function NotificationList() {
  const router = useRouter();
  const [notifications, setNotifications] = useState(MOCK_NOTIFICATIONS);

  const handleMarkAllAsRead = () => {
    setNotifications(
      notifications.map((n) => ({ ...n, isRead: true }))
    );
  };

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-4 mb-6">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-xl font-bold text-white hover:text-primary-lime transition-colors"
        >
          <span className="w-8 h-8 rounded-full border border-dark-borderLight flex items-center justify-center">
            <BackArrowIcon className="w-4 h-4 text-white hover:text-primary-lime transition-colors" size={16} />
          </span>
          <span>Notifications</span>
        </button>

        <CustomButton
          title="Mark All As Read"
          function={handleMarkAllAsRead}
          variant="outline"
          className="!py-2 !px-4 !text-xs !font-bold rounded-full"
        />
      </div>

      <div className="flex flex-col gap-4">
        {notifications.map((item) => (
          <NotificationItem key={item.id} notification={item} />
        ))}
      </div>
    </div>
  );
}
