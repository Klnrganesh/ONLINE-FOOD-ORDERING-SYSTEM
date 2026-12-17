(() => {
  const cookie = (name) => {
    const entry = document.cookie.split("; ").find((part) => part.startsWith(`${name}=`));
    return entry ? decodeURIComponent(entry.split("=").slice(1).join("=")) : "";
  };

  const showToast = (message, isError = false) => {
    const region = document.getElementById("toastRegion");
    if (!region) return;
    const toast = document.createElement("div");
    toast.className = `toast${isError ? " toast-error" : ""}`;
    toast.textContent = message;
    region.appendChild(toast);
    window.setTimeout(() => toast.remove(), 2800);
  };

  const updateCount = (count) => {
    const counter = document.getElementById("cartCount");
    if (counter) counter.textContent = count;
  };

  const updateSummary = (data) => {
    const fields = {
      "[data-subtotal]": data.subtotal,
      "[data-tax]": data.tax,
      "[data-delivery]": data.delivery_fee,
      "[data-total]": data.total
    };
    Object.entries(fields).forEach(([selector, value]) => {
      const target = document.querySelector(selector);
      if (target) target.textContent = `₹${value}`;
    });
    const discount = document.querySelector("[data-discount]");
    if (discount) discount.textContent = `−₹${data.discount}`;
    const discountRow = document.querySelector(".summary-discount");
    if (discountRow) discountRow.hidden = Number(data.discount) <= 0;
    const couponInput = document.getElementById("coupon-code");
    if (couponInput) couponInput.value = data.coupon_code;
    const couponStatus = document.getElementById("couponStatus");
    const removeCoupon = document.querySelector("[data-remove-coupon]");
    if (data.coupon_code) {
      if (couponStatus) couponStatus.textContent = `${data.coupon_code} applied.`;
      if (!removeCoupon) {
        const form = document.getElementById("couponForm");
        if (form) {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "coupon-remove";
          button.dataset.removeCoupon = "";
          button.dataset.url = form.dataset.removeUrl;
          button.textContent = "Remove coupon";
          form.appendChild(button);
        }
      }
    } else if (removeCoupon) {
      removeCoupon.remove();
      if (couponStatus && couponStatus.textContent.includes("applied")) {
        couponStatus.textContent = "Coupon removed.";
      }
    }
    updateCount(data.count);
  };

  const post = async (url, body) => {
    const response = await fetch(url, {
      method: "POST",
      headers: {
        "X-CSRFToken": cookie("csrftoken"),
        ...(body ? { "Content-Type": "application/json" } : {})
      },
      ...(body ? { body: JSON.stringify(body) } : {})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.message || "Something went wrong. Please try again.");
    return data;
  };

  document.addEventListener("click", async (event) => {
    const removeCoupon = event.target.closest("[data-remove-coupon]");
    if (removeCoupon) {
      try {
        const data = await post(removeCoupon.dataset.url);
        updateSummary(data);
        const status = document.getElementById("couponStatus");
        if (status) status.textContent = "Coupon removed.";
        const input = document.getElementById("coupon-code");
        if (input) input.value = "";
        removeCoupon.remove();
      } catch (error) {
        showToast(error.message, true);
      }
      return;
    }

    const addButton = event.target.closest(".add-btn");
    if (addButton) {
      addButton.disabled = true;
      try {
        const data = await post(addButton.dataset.url);
        updateCount(data.count);
        showToast(data.message);
      } catch (error) {
        showToast(error.message, true);
      } finally {
        addButton.disabled = false;
      }
      return;
    }

    const stepButton = event.target.closest("[data-quantity-step]");
    const removeButton = event.target.closest("[data-remove-item]");
    if (!stepButton && !removeButton) return;
    const row = event.target.closest("[data-cart-row]");
    if (!row) return;
    const quantityOutput = row.querySelector("[data-quantity]");
    const currentQuantity = Number(quantityOutput.value || quantityOutput.textContent);
    const quantity = removeButton
      ? 0
      : currentQuantity + Number(stepButton.dataset.quantityStep);
    const endpoint = removeButton ? row.dataset.removeUrl : row.dataset.updateUrl;
    try {
      const data = await post(endpoint, removeButton ? null : { quantity });
      updateSummary(data);
      if (quantity === 0) {
        row.remove();
        if (!document.querySelector("[data-cart-row]")) window.location.reload();
      } else {
        quantityOutput.textContent = quantity;
        row.querySelector("[data-line-total]").textContent = `₹${data.line_total}`;
      }
    } catch (error) {
      showToast(error.message, true);
    }
  });

  const couponForm = document.getElementById("couponForm");
  if (couponForm) {
    couponForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const input = couponForm.querySelector('input[name="code"]');
      const status = document.getElementById("couponStatus");
      const button = couponForm.querySelector('button[type="submit"]');
      button.disabled = true;
      try {
        const data = await post(couponForm.dataset.url, { code: input.value.trim() });
        updateSummary(data);
        if (status) status.textContent = data.message;
        if (!couponForm.querySelector("[data-remove-coupon]")) {
          const remove = document.createElement("button");
          remove.type = "button";
          remove.className = "coupon-remove";
          remove.dataset.removeCoupon = "";
          remove.dataset.url = couponForm.dataset.removeUrl;
          remove.textContent = "Remove";
          couponForm.appendChild(remove);
        }
        showToast(data.message);
      } catch (error) {
        if (status) status.textContent = error.message;
        showToast(error.message, true);
      } finally {
        button.disabled = false;
      }
    });
  }

  const navToggle = document.querySelector(".nav-toggle");
  if (navToggle) {
    navToggle.addEventListener("click", () => {
      const expanded = navToggle.getAttribute("aria-expanded") === "true";
      navToggle.setAttribute("aria-expanded", String(!expanded));
      document.querySelector(".primary-nav").classList.toggle("nav-open", !expanded);
    });
  }

  const checkoutForm = document.getElementById("checkoutForm");
  if (checkoutForm) {
    const phone = checkoutForm.querySelector('input[name="phone"]');
    const validate = (field) => {
      if (field.name === "phone" && field.value) {
        field.setCustomValidity(/^[6-9]\d{9}$/.test(field.value.trim())
          ? ""
          : "Enter a valid 10-digit Indian mobile number.");
      }
      field.setAttribute("aria-invalid", String(!field.checkValidity()));
    };
    checkoutForm.querySelectorAll("input, textarea, select").forEach((field) => {
      field.addEventListener("input", () => validate(field));
      field.addEventListener("blur", () => validate(field));
    });
    checkoutForm.addEventListener("submit", (event) => {
      checkoutForm.querySelectorAll("input, textarea, select").forEach(validate);
      if (!checkoutForm.checkValidity()) {
        event.preventDefault();
        checkoutForm.reportValidity();
      } else {
        const button = document.getElementById("placeOrder");
        if (button) {
          button.disabled = true;
          button.textContent = "Placing your order…";
        }
      }
    });
    if (phone) validate(phone);
  }

  document.querySelectorAll("[data-copy-code]").forEach((button) => {
    button.addEventListener("click", async () => {
      const label = button.querySelector("span");
      try {
        await navigator.clipboard.writeText(button.dataset.copyCode);
        if (label) label.textContent = "Copied!";
      } catch {
        if (label) label.textContent = `Copy ${button.dataset.copyCode}`;
      }
    });
  });
})();
