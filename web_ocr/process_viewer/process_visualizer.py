"""
process_visualizer.py — 按 PaddleOCR 源码实际函数调用展示
══════════════════════════════════════════════════════════════

检测 (TextDetRunnerPredictor.process 源码):
  pre_tfs["Read"] → pre_tfs["Resize"] → pre_tfs["Normalize"]
  → pre_tfs["ToCHW"] → pre_tfs["ToBatch"] → runner(x) → post_op(...)

识别 (TextRecRunnerPredictor.process 源码):
  pre_tfs["Read"] → pre_tfs["ReisizeNorm"] → pre_tfs["ToBatch"]
  → runner(x) → post_op(...)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2, numpy as np
from PIL import Image, ImageDraw
import io, base64, random
from paddlex.inference.pipelines.ocr.result import draw_box_txt_fine
from paddlex.utils.fonts import SIMFANG_FONT

def _b64(img):
    if img is None or img.size == 0: return ""
    if img.dtype != np.uint8: img = np.clip(img, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode()}" if ok else ""

def generate_process_visuals(page, img, pipeline):
    dm = pipeline.text_det_model; rm = pipeline.text_rec_model
    pre = page.get('doc_preprocessor_res', {}).get('output_img')
    if pre is None: pre = img
    rp=page.get('rec_polys',[]); rb=page.get('rec_boxes',[])
    rt=page.get('rec_texts',[]); rs=page.get('rec_scores',[])
    twb=page.get('text_word_boxes',[]); tw=page.get('text_word',[])
    twr=page.get('text_word_region',[])
    if hasattr(rb,'tolist'): rb=rb.tolist()
    S=[]

    # ═══ 0: 输入 ═══
    S.append(dict(stage=0, title='ocr.predict(input)', icon='📥', image=_b64(img),
        desc='PaddleOCR 管线入口。BGR numpy 数组。',
        tech={'尺寸':f'{img.shape[1]}×{img.shape[0]}'}))

    # ═══ 1: doc_preprocessor ═══
    S.append(dict(stage=1, title='doc_preprocessor', icon='🔧', image=_b64(pre),
        desc='管线第一步：内置 doc_preprocessor 对图像做归一化/增强。输出作为检测输入。'))

    # ═══ 检测: 按 TextDetRunnerPredictor.process 源码 ═══
    # Read
    raw = dm.pre_tfs['Read'](imgs=[pre]); ri = raw[0].copy()
    S.append(dict(stage=2, title='det: pre_tfs["Read"]', icon='📖', image=_b64(ri),
        desc='源码: batch_raw_imgs = self.pre_tfs["Read"](imgs=batch_data.instances)'))

    # Resize
    resized, shapes = dm.pre_tfs['Resize'](imgs=raw, limit_side_len=dm.limit_side_len,
                                            limit_type=dm.limit_type, max_side_limit=dm.max_side_limit)
    rsz = resized[0].copy()
    S.append(dict(stage=3, title='det: pre_tfs["Resize"]', icon='📐', image=_b64(rsz),
        desc=f'源码: batch_imgs, batch_shapes = self.pre_tfs["Resize"](imgs=..., limit_side_len={dm.limit_side_len}, limit_type="{dm.limit_type}")',
        tech={'变换':'DetResizeForTest','缩放后':f'{rsz.shape[1]}×{rsz.shape[0]}'}))

    # Normalize
    nl = dm.pre_tfs['Normalize'](imgs=list(resized)); n = nl[0]
    m=np.array([0.485,0.456,0.406],dtype=np.float32).reshape(1,1,3)
    s=np.array([0.229,0.224,0.225],dtype=np.float32).reshape(1,1,3)
    nv = (n*s+m).clip(0,1)*255
    S.append(dict(stage=4, title='det: pre_tfs["Normalize"]', icon='🔢', image=_b64(nv.astype(np.uint8)),
        desc='源码: batch_imgs = self.pre_tfs["Normalize"](imgs=batch_imgs)。(pixel/255-mean)/std。图=反归一化复原。',
        tech={'公式':'(pixel/255 - mean) / std','mean':'[0.485,0.456,0.406]','std':'[0.229,0.224,0.225]'}))

    # ToCHW
    cl = dm.pre_tfs['ToCHW'](imgs=list(nl)); chw = cl[0]
    S.append(dict(stage=5, title='det: pre_tfs["ToCHW"]', icon='🔄', image='',
        desc=f'源码: batch_imgs = self.pre_tfs["ToCHW"](imgs=batch_imgs)。HWC→CHW。输出 shape={tuple(chw.shape)}。'))

    # ToBatch
    batch = dm.pre_tfs['ToBatch'](imgs=list(cl))
    S.append(dict(stage=6, title='det: pre_tfs["ToBatch"]', icon='🔄', image='',
        desc=f'源码: x = self.pre_tfs["ToBatch"](imgs=batch_imgs)。添加 batch 维度。'))

    # runner
    raw_preds = dm.runner(x=batch)
    prob = raw_preds[0]
    if prob.ndim==4: prob=prob[0,0]
    elif prob.ndim==3: prob=prob[0]
    hm=(prob-prob.min())/(prob.max()-prob.min()+1e-8)
    ov=cv2.addWeighted(rsz,0.4,cv2.applyColorMap((hm*255).astype(np.uint8),cv2.COLORMAP_JET),0.6,0)
    S.append(dict(stage=7, title='det: runner(x)', icon='🧠', image=_b64(ov),
        desc='源码: batch_preds = self.runner(x=x)。MobileNetV3+FPN+DB Head 输出概率图。概率图叠加在原图上：红/黄=文字区域高概率。',
        tech={'模型':'MobileNetV3+FPN+DB Head','输出shape':f'{prob.shape}','值域':f'[{prob.min():.4f},{prob.max():.4f}]'}))

    # post_op
    polys, scores = dm.post_op(raw_preds, shapes, thresh=dm.thresh,
                                box_thresh=dm.box_thresh, unclip_ratio=dm.unclip_ratio)
    pl=[np.array(p) for p in polys] if isinstance(polys,list) else list(polys)
    vp=rsz.copy(); random.seed(42)
    for p in pl:
        c=(random.randint(30,220),random.randint(30,220),random.randint(30,220))
        try: cv2.polylines(vp,[np.array(p,dtype=np.int32).reshape((-1,1,2))],True,c,2)
        except: continue
    S.append(dict(stage=8, title='det: post_op(...)', icon='📐', image=_b64(vp),
        desc='源码: polys, scores = self.post_op(batch_preds, batch_shapes, thresh=..., box_thresh=..., unclip_ratio=...)。概率图→二值化→轮廓→Vatti裁剪→四边形拟合→坐标映射。',
        tech={'thresh':str(dm.thresh),'box_thresh':str(dm.box_thresh),'unclip_ratio':str(dm.unclip_ratio),
              '输出 dt_polys':str(len(pl)),'输出 dt_scores':str(len(scores[0]) if isinstance(scores,list) and scores else 0)}))

    # ═══ 识别: 按 TextRecRunnerPredictor.process 源码 ═══
    if len(rb)>0 and len(rt)>0:
        b0=rb[0]; t0=rt[0]
        x1,y1,x2,y2=int(b0[0]),int(b0[1]),int(b0[2]),int(b0[3])
        crop=pre[y1:y2,x1:x2]

        rbatch = list(rm.batch_sampler([crop]))[0]

        # Read
        rraw = rm.pre_tfs['Read'](imgs=rbatch.instances); rv = rraw[0].copy()
        S.append(dict(stage=9, title='rec: pre_tfs["Read"]', icon='📖', image=_b64(rv),
            desc=f'源码: batch_raw_imgs = self.pre_tfs["Read"](imgs=batch_data.instances)。读入第0行裁剪区域: "{t0}"。'))

        # ReisizeNorm
        rnormed = rm.pre_tfs['ReisizeNorm'](imgs=rraw); rn = rnormed[0]
        mean_r=np.array([0.5,0.5,0.5],dtype=np.float32).reshape(3,1,1)
        std_r=np.array([0.5,0.5,0.5],dtype=np.float32).reshape(3,1,1)
        rvis = (rn*std_r+mean_r).clip(0,1)*255; rvis=rvis.transpose(1,2,0).astype(np.uint8)
        S.append(dict(stage=10, title='rec: pre_tfs["ReisizeNorm"]', icon='📥', image=_b64(rvis),
            desc='源码: batch_imgs = self.pre_tfs["ReisizeNorm"](imgs=batch_raw_imgs)。Resize(高48px)+Normalize(mean=std=0.5) 合并执行。图=反归一化复原。',
            tech={'变换':'ReisizeNorm','输出shape':f'{tuple(rn.shape)}','mean/std':'[0.5,0.5,0.5]'}))

        # ToBatch
        rbatch_x = rm.pre_tfs['ToBatch'](imgs=list(rnormed))
        S.append(dict(stage=11, title='rec: pre_tfs["ToBatch"]', icon='🔄', image='',
            desc='源码: x = self.pre_tfs["ToBatch"](imgs=batch_imgs)。添加 batch 维度。'))

        # runner
        raw_out = rm.runner(x=rbatch_x)
        logits = raw_out[0]
        if hasattr(logits,'numpy'): logits=logits.numpy()
        if logits.ndim==4: logits=logits[0,0]
        elif logits.ndim==3: logits=logits[0]
        S.append(dict(stage=12, title='rec: runner(x)', icon='🧠', image='',
            desc=f'源码: batch_preds = self.runner(x=x)。SVTR 输出 CTC logits。shape=({logits.shape[0]}, {logits.shape[1]})。{logits.shape[0]}帧×{logits.shape[1]}类。',
            tech={'模型':'SVTR','输出shape':str(logits.shape),'含义':'每帧在所有字符类别上的未归一化分数(logits)'}))

        # post_op
        S.append(dict(stage=13, title='rec: post_op(...)', icon='🔓', image='',
            desc=f'源码: texts, scores = self.post_op(batch_preds, return_word_box=..., wh_ratio_list=..., max_wh_ratio=...)。CTC greedy decode(logits→argmax→merge→dedup) + 词分割。输出 rec_text="{t0}", rec_score={rs[0]:.3f}。',
            tech={'识别文字':f'"{t0}"','置信度':f'{rs[0]:.3f}','解码':'CTC Greedy Decode'}))

    # ═══ 最终输出: page 对象字段 ═══
    vw=pre.copy(); random.seed(123)
    for li,(wbs,words) in enumerate(zip(twb,tw)):
        bc=(random.randint(30,200),random.randint(30,200),random.randint(30,200))
        for wi,(wb,word) in enumerate(zip(wbs,words)):
            try:
                x1,y1,x2,y2=int(wb[0]),int(wb[1]),int(wb[2]),int(wb[3])
                c=tuple(min(255,bc[j]+wi*20) for j in range(3))
                cv2.rectangle(vw,(x1,y1),(x2,y2),c,2)
                cv2.putText(vw,str(word),(x1+2,y1-4),cv2.FONT_HERSHEY_SIMPLEX,0.4,c,1)
            except: continue
    S.append(dict(stage=14, title="page['text_word_boxes'] + page['text_word']", icon='📝', image=_b64(vw),
        desc='return_word_box=True 时返回的词级分割结果。'))

    h,w=pre.shape[:2]
    va=np.ones((h,w,3),dtype=np.uint8)*255; vb=np.ones((h,w,3),dtype=np.uint8)*255
    CL=[(50,50,220),(50,160,50),(220,100,50),(0,130,200),(180,50,160),(160,160,0)]
    cg=0
    for li,wrs in enumerate(twr):
        c=CL[li%len(CL)]; lt=rt[li] if li<len(rt) else ""
        for wc in wrs:
            for cp in wc:
                try:
                    a=np.array(cp,dtype=np.int32)
                    if np.max(a[:,0])-np.min(a[:,0])<2: cg+=1; continue
                    ch=lt[cg] if cg<len(lt) else '?'
                    va=cv2.bitwise_and(va, draw_box_txt_fine((w,h),a,ch,SIMFANG_FONT.path))
                    cv2.polylines(vb,[a.reshape((-1,1,2))],True,c,1)
                except: pass
                cg+=1
    S.append(dict(stage=15, title="page['text_word_region']", icon='🔤',
        image=_b64(cv2.bitwise_and(va,vb)),
        desc='逐字符四边形坐标。'))

    return S
