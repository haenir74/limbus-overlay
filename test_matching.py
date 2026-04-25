import cv2
import numpy as np
import os
import json
import sys

def test_methods():
    sys.path.append('./main')
    from window_manager import WindowManager

    target_process_name = "LimbusCompany"
    window_mgr = WindowManager(target_process_name)
    window = window_mgr.get_window()
    if not window_mgr.is_capturable(window):
        print("Game not found or minimized.")
        return

    with open("./regions.json", encoding='utf-8') as f:
        regions = json.load(f)
    
    slot = regions["slots"][0]
    monitor = {
        "left": window.left + slot["left"],
        "top": window.top + slot["top"],
        "width": slot["width"],
        "height": slot["height"],
    }
    
    import mss
    with mss.mss() as sct:
        sct_img = sct.grab(monitor)
        img_bgr = np.array(sct_img)[:, :, :3]
        slot_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # 1. Native Size Templates
    templates_native = {}
    templates_220 = {}
    
    for root, _, files in os.walk("./limbus_images"):
        for filename in files:
            if not filename.lower().endswith(('.png', '.jpg', '.webp', '.bmp')): continue
            path = os.path.join(root, filename)
            buf = np.fromfile(path, dtype=np.uint8)
            img_rgba = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
            if img_rgba is None: continue
            
            if len(img_rgba.shape) == 3 and img_rgba.shape[2] == 4:
                img_gray = cv2.cvtColor(img_rgba, cv2.COLOR_BGRA2GRAY)
                mask = img_rgba[:, :, 3]
                mask = np.where(mask > 128, 255, 0).astype(np.uint8)
            else:
                img_gray = cv2.cvtColor(img_rgba, cv2.COLOR_BGR2GRAY) if len(img_rgba.shape) == 3 else img_rgba
                mask = np.full(img_gray.shape, 255, dtype=np.uint8)

            key = os.path.relpath(path, "./limbus_images").replace(os.sep, '/')
            
            # Native size (resize template to slot size)
            img_native = cv2.resize(img_gray, (slot["width"], slot["height"]), interpolation=cv2.INTER_AREA)
            mask_native = cv2.resize(mask, (slot["width"], slot["height"]), interpolation=cv2.INTER_NEAREST)
            templates_native[key] = {'img': img_native, 'mask': mask_native}

            # 220x400 size
            img_220 = cv2.resize(img_gray, (220, 400), interpolation=cv2.INTER_AREA)
            mask_220 = cv2.resize(mask, (220, 400), interpolation=cv2.INTER_NEAREST)
            templates_220[key] = {'img': img_220, 'mask': mask_220}

    resized_slot_220 = cv2.resize(slot_gray, (220, 400), interpolation=cv2.INTER_AREA)
    padded_220 = cv2.copyMakeBorder(resized_slot_220, 5, 5, 5, 5, cv2.BORDER_REPLICATE)
    padded_native = cv2.copyMakeBorder(slot_gray, 5, 5, 5, 5, cv2.BORDER_REPLICATE)

    def run_test(target, tpl_dict, method, use_mask=True):
        best_name, best_score = "", -1
        for name, tpl in tpl_dict.items():
            if use_mask:
                res = cv2.matchTemplate(target, tpl['img'], method, mask=tpl['mask'])
            else:
                res = cv2.matchTemplate(target, tpl['img'], method)
            score = res.max()
            if score > best_score: best_score, best_name = score, name
        return best_name, best_score

    print("--- Test Results ---")
    n, s = run_test(padded_220, templates_220, cv2.TM_CCORR_NORMED, True)
    print(f"1. 220x400 CCORR Masked: {n} ({s:.4f})")
    
    n, s = run_test(padded_native, templates_native, cv2.TM_CCORR_NORMED, True)
    print(f"2. Native Size CCORR Masked: {n} ({s:.4f})")

    # Laplacian
    laplacian_slot = cv2.Laplacian(padded_native, cv2.CV_8U)
    lap_templates = {k: {'img': cv2.Laplacian(v['img'], cv2.CV_8U), 'mask': v['mask']} for k, v in templates_native.items()}
    n, s = run_test(laplacian_slot, lap_templates, cv2.TM_CCORR_NORMED, True)
    print(f"3. Native Size Laplacian CCORR Masked: {n} ({s:.4f})")

    # Blur
    blur_slot = cv2.GaussianBlur(padded_native, (5, 5), 0)
    blur_templates = {k: {'img': cv2.GaussianBlur(v['img'], (5, 5), 0), 'mask': v['mask']} for k, v in templates_native.items()}
    n, s = run_test(blur_slot, blur_templates, cv2.TM_CCORR_NORMED, True)
    print(f"4. Native Size Blurred CCORR Masked: {n} ({s:.4f})")

    # 5. CCOEFF_NORMED + Blur on Native Size
    n, s = run_test(blur_slot, blur_templates, cv2.TM_CCOEFF_NORMED, True)
    print(f"5. Native Size Blurred CCOEFF Masked: {n} ({s:.4f})")

    # 6. Multi-scale CCOEFF_NORMED (Scale template from 0.9 to 1.1)
    best_name, best_score = "", -1
    for name, tpl_dict in templates_native.items():
        tpl_img = tpl_dict['img']
        tpl_mask = tpl_dict['mask']
        for scale in [0.95, 0.98, 1.0, 1.02, 1.05]:
            scaled_tpl = cv2.resize(tpl_img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            scaled_mask = cv2.resize(tpl_mask, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
            if scaled_tpl.shape[0] > padded_native.shape[0] or scaled_tpl.shape[1] > padded_native.shape[1]:
                continue
            res = cv2.matchTemplate(padded_native, scaled_tpl, cv2.TM_CCOEFF_NORMED, mask=scaled_mask)
            score = res.max()
            if score > best_score:
                best_score = score
                best_name = name
    print(f"6. Multi-scale Native CCOEFF Masked: {best_name} ({best_score:.4f})")

    # 7. Color BGR + CCORR_NORMED Masked
    templates_color_native = {}
    for root, _, files in os.walk("./limbus_images"):
        for filename in files:
            if not filename.lower().endswith(('.png', '.jpg', '.webp', '.bmp')): continue
            path = os.path.join(root, filename)
            buf = np.fromfile(path, dtype=np.uint8)
            img_rgba = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED)
            if img_rgba is None: continue
            
            if len(img_rgba.shape) == 3 and img_rgba.shape[2] == 4:
                img_color = img_rgba[:, :, :3]
                mask = img_rgba[:, :, 3]
                mask = np.where(mask > 128, 255, 0).astype(np.uint8)
            else:
                img_color = img_rgba
                mask = np.full(img_color.shape[:2], 255, dtype=np.uint8)
            
            img_color_native = cv2.resize(img_color, (slot["width"], slot["height"]), interpolation=cv2.INTER_AREA)
            mask_native = cv2.resize(mask, (slot["width"], slot["height"]), interpolation=cv2.INTER_NEAREST)
            key = os.path.relpath(path, "./limbus_images").replace(os.sep, '/')
            templates_color_native[key] = {'img': img_color_native, 'mask': mask_native}

    padded_color_native = cv2.copyMakeBorder(img_bgr, 5, 5, 5, 5, cv2.BORDER_REPLICATE)
    
    n, s = run_test(padded_color_native, templates_color_native, cv2.TM_CCORR_NORMED, True)
    print(f"7. Native Color CCORR Masked: {n} ({s:.4f})")

    # 8. Blurred Color BGR + CCORR_NORMED Masked
    blur_color_slot = cv2.GaussianBlur(padded_color_native, (5, 5), 0)
    blur_color_templates = {k: {'img': cv2.GaussianBlur(v['img'], (5, 5), 0), 'mask': v['mask']} for k, v in templates_color_native.items()}
    n, s = run_test(blur_color_slot, blur_color_templates, cv2.TM_CCORR_NORMED, True)
    print(f"8. Native Blurred Color CCORR Masked: {n} ({s:.4f})")

    # 9. ORB Feature Matching
    orb = cv2.ORB_create(nfeatures=500)
    # Mask out the slot
    slot_masked = cv2.bitwise_and(slot_gray, slot_gray, mask=templates_native['packs/신앙과_침식.webp']['mask'])
    kp_slot, des_slot = orb.detectAndCompute(slot_masked, None)
    
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    best_name, best_score = "", -1
    if des_slot is not None:
        for name, tpl_dict in templates_native.items():
            kp_tpl, des_tpl = orb.detectAndCompute(tpl_dict['img'], mask=tpl_dict['mask'])
            if des_tpl is None: continue
            matches = bf.match(des_slot, des_tpl)
            # Use sum of distances or number of good matches
            # Let's use number of matches with distance < 50
            good_matches = [m for m in matches if m.distance < 50]
            score = len(good_matches)
            if score > best_score:
                best_score = score
                best_name = name
    print(f"9. ORB Feature Matches: {best_name} ({best_score} matches)")

    # 10. Cropped Center 70%
    h, w = slot["height"], slot["width"]
    y1, y2 = int(h * 0.15), int(h * 0.85)
    x1, x2 = int(w * 0.15), int(w * 0.85)
    
    cropped_slot = padded_native[y1+5:y2+5, x1+5:x2+5] # +5 for padding offset
    
    templates_cropped = {}
    for name, tpl_dict in templates_native.items():
        img_cropped = tpl_dict['img'][y1:y2, x1:x2]
        mask_cropped = tpl_dict['mask'][y1:y2, x1:x2]
        templates_cropped[name] = {'img': img_cropped, 'mask': mask_cropped}
        
    n, s = run_test(cropped_slot, templates_cropped, cv2.TM_CCORR_NORMED, True)
    print(f"10. Center Cropped CCORR Masked: {n} ({s:.4f})")

if __name__ == "__main__":
    test_methods()
