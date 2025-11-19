document.addEventListener("DOMContentLoaded", () => {
  // 全选功能
  document.querySelectorAll("input[data-action='select-all']").forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const form = checkbox.closest("form");
      if (!form) return;
      form.querySelectorAll('input[type="checkbox"][name="vehicle_ids"]').forEach((cb) => {
        cb.checked = checkbox.checked;
      });
    });
  });

  // 弹窗功能
  const modalOverlay = document.getElementById("modal-overlay");
  const modalTitle = document.getElementById("modal-title");
  const modalBody = document.getElementById("modal-body");
  const modalClose = document.getElementById("modal-close");
  const modalConfirm = document.getElementById("modal-confirm");
  const modalContent = modalOverlay.querySelector(".modal-content");

  function showModal(category, message) {
    // 根据类别设置标题和样式
    let title = "提示";
    let icon = "";
    if (category === "success") {
      title = "成功";
      icon = "✓";
      modalContent.classList.add("modal-success");
      modalContent.classList.remove("modal-warning", "modal-danger");
    } else if (category === "warning") {
      title = "警告";
      icon = "⚠";
      modalContent.classList.add("modal-warning");
      modalContent.classList.remove("modal-success", "modal-danger");
    } else if (category === "danger") {
      title = "错误";
      icon = "✕";
      modalContent.classList.add("modal-danger");
      modalContent.classList.remove("modal-success", "modal-warning");
    } else {
      modalContent.classList.remove("modal-success", "modal-warning", "modal-danger");
    }

    modalTitle.textContent = title;
    modalBody.innerHTML = `<div class="modal-icon">${icon}</div><div class="modal-message">${message}</div>`;
    modalOverlay.style.display = "flex";
    document.body.style.overflow = "hidden";
  }

  function hideModal() {
    modalOverlay.style.display = "none";
    document.body.style.overflow = "";
  }
  
  // 通用关闭事件
  modalOverlay.addEventListener("click", (e) => {
    if (e.target === modalOverlay) {
      hideModal();
    }
  });

  // 显示 flash 消息
  if (window.flashMessages && window.flashMessages.length > 0) {
    let messageIndex = 0;
    
    function showNextMessage() {
      if (messageIndex < window.flashMessages.length) {
        const msg = window.flashMessages[messageIndex];
        showModal(msg.category, msg.message);
        messageIndex++;
      } else {
        hideModal();
      }
    }
    
    // 为确认按钮和关闭按钮添加事件处理
    const handleConfirm = () => {
      if (messageIndex < window.flashMessages.length) {
        showNextMessage();
      } else {
        hideModal();
      }
    };
    
    const handleClose = () => {
      messageIndex = window.flashMessages.length; // 跳过剩余消息
      hideModal();
    };
    
    modalConfirm.addEventListener("click", handleConfirm);
    modalClose.addEventListener("click", handleClose);
    
    // 显示第一条消息
    showNextMessage();
  } else {
    // 如果没有 flash 消息，使用默认的关闭行为
    modalClose.addEventListener("click", hideModal);
    modalConfirm.addEventListener("click", hideModal);
  }
});

