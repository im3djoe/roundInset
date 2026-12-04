##--------------------------------------------------------------------------
## ScriptName : round inset
## Contents   : protect corner from intersection while extrude face
## Author     : Joe Wu
## URL        : https://www.youtube.com/@Im3dJoe
## Since      : 2023/11
## Version    : 1.0 public release
##            : 1.01 fix bug, scaleV not found
##            : 1.15 improveing UI and Speed
##            : 1.17 fix mesh without corner
##            : 1.19 improveing minimum length slider and Undo button
##            : 1.20 new idea to display corner edges
##            : 1.21 improve UI and bug fix
##            : 1.22 more stable version
##            : 1.23 add even Inner corner
##            : 1.24 user select inset edges
##            : 1.25 refine edge mode by holding control key and press on inset button
##            : 1.26 inner edges support
##            : 1.28 fillet stright line edge loop avoid error
##            : 1.29 improve refine swtich
##            : 1.30 fix stright line detect bug
##            : 1.31 undo works better, but reFine breaks
##            : 1.32 redesign UI
##            : 1.33 fixed UI, but bug with reFineMySelect()
##            : 1.34 still fixing bug
##            : 1.35 bug fixed, imporve undo method, plan for pre-edge detect mode
##            : 1.38 update method with edgeloop angle 
##            : 1.41 debug slider activity 
##            : 1.54 improving overlength fillter
##            : 1.59 improving round corner accuracy
##            : 1.60 add scriptJob, public test?
##            : 1.61 add offset node to fix blendshap can not go over 10
##            : 1.62 hidden unwant in outliner
##            : 1.68 fix bug
## Install    : copy and paste script into a python tab in maya script editor
##--------------------------------------------------------------------------

import maya.cmds as mc
import math
import re
import maya.mel as mel
import maya.OpenMaya as OpenMaya

def roundInset():
    cmd = 'source dagMenuProc;'
    mel.eval(cmd)
    global insetDataPP
    global insetMesh
    global insetFace
    global insetDataEdgeLoopList
    global insetMeshVolume
    global insetInnerEdges
    global updatedNewSelEdge
    updatedNewSelEdge = []
    insetInnerEdges = []
    insetDataEdgeLoopList = []
    insetDataPP = []
    insetMesh = ''
    insetFace = ''
    insetMeshVolume = 0
    if mc.window('RoundInsetUI', exists = True):
        mc.deleteUI('RoundInsetUI')
    RoundInsetUI = mc.window('RoundInsetUI', title='Round Inset v1.68',w = 240, s = 1 ,mxb = False, mnb = False)
    mc.columnLayout(adj=1)
    mc.text(l='')
    mc.rowColumnLayout(nc=3, cw=[(1, 300), (2, 20),(3, 5),(4, 90),(5, 10)] )
    mc.columnLayout(adj=1)
    mc.rowColumnLayout(nc=2, cw=[(1, 270), (2, 20)] )
    mc.floatSliderGrp('rInsetV', en = 0, cw3=[60,40,0], label='Offset   ', field=True,v=0.01, min= -1, max= 1, step=0.001)
    mc.button('rInsetVMax',l='+', c='slipderMax("rInsetV")', en = 1,bgc=[0.28,0.28,0.28])
    mc.floatSliderGrp('rBevelRound', en = 0, cw3=[60,40,0], label='Round   ', field=True, v=0 , min=-1, max= 1 ,step=0.001)
    mc.button('rBevelRoundMax',l='+', c='slipderMax("rBevelRound")', en = 1,bgc=[0.28,0.28,0.28])
    mc.floatSliderGrp('rBevelAngle', en = 0, cw3=[60,40,0], cc='rBevelAngleUpdate()', dc='rBevelAngleUpdate()', label='Angle   ', field=True, v=80, min=60, max= 90, fmn = 0, fmx = 180, step=0.1)
    #mc.button('rBevelLengthMax',l='+',  c='slipderMax("rBevelLength")', en = 1,bgc=[0.28,0.28,0.28])
    mc.setParent( '..' )
    mc.setParent( '..' )
    mc.setParent( '..' )
    mc.text(l='')
    mc.rowColumnLayout(nc=6, cw=[(1, 10),(2, 60),(3, 60),(4, 60),(5, 60),(6, 60)] )
    mc.text(l='')
    mc.button('InsetButton',          l='Inset',  en=1, c='roundInsetRun()', bgc=[0.18,0.48,0.18])
    mc.button('reFineButton',         l='Refine', en=0, c='reFineSwtich()', bgc=[0.18,0.18,0.18])
    mc.button('InnerCornerEvenButton',l='Even',   en=0, c='evenInnerCorner()', bgc=[0.18,0.18,0.18])
    mc.button('InsetRemoveButton',    l='Remove', en=0, c='roundInsetRemove()',bgc=[0.18,0.18,0.18])
    mc.button('InsetCleaneButton',    l='Done',   en=1, c='roundInsetClean()', bgc=[0.48,0.18,0.18])
    mc.setParent( '..' )
    mc.text(l='')
    mc.showWindow(RoundInsetUI)


def slipderMax(name):
    sliderName = name
    currentMaxV = mc.floatSliderGrp(sliderName, q = 1, max=1)
    currentMinV = mc.floatSliderGrp(sliderName, q = 1, min=1)
    mc.floatSliderGrp(sliderName, e = 1, min = currentMinV*2, max= currentMaxV*2)


def roundInsetRemove():
    global insetFace
    global insetMesh
    global insetDataEdgeLoopList
    shape_node = mc.listRelatives(insetMesh, shapes=True) 
    source_shape = shape_node[-1]
    destination_shape = shape_node[0]
    if insetFace:
        history_nodes = mc.listHistory(insetMesh)
        delList = ["polyExtrudeFace1", "polyCrease1", "insetOffsetNod*"]
        for d in delList:
            if mc.objExists(d):
                mc.delete(d)
        mc.select(insetFace)
    mc.floatSliderGrp('rInsetV', e=1, v=0.01, min=-1, max= 1,fmx = 10, step=0.001)
    mc.floatSliderGrp('rBevelAngle',e=1, en = 0)
    mc.floatSliderGrp('rBevelRound', e=1 ,en=0, v=0, min=-1, max= 1, step=0.001)
    if mc.objExists('insetDataEdgeLoopListKeep'):
        mc.delete('insetDataEdgeLoopListKeep')
    if mc.objExists('cornerDisp'):
        mc.setAttr('cornerDisp.creaseLevel', 0)
        mc.delete('cornerDisp')
    if insetMesh:
        mc.select(insetMesh)
        mc.delete(all=1, e=1, ch=1)
        cmd  = 'doMenuComponentSelectionExt("' + insetMesh + '", "facet" , 0);'
        mel.eval(cmd)
        mc.select(insetFace)
    insetFace = ''
    insetMesh = ''
    insetDataEdgeLoopList = []
    mc.setToolTo('Move')
    mc.button('InsetButton',             e=1, en=1, bgc=[0.18,0.48,0.18])
    mc.button('reFineButton',l='Refine', e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InnerCornerEvenButton',   e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetRemoveButton',       e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetCleaneButton',       e=1, en=1, bgc=[0.48,0.18,0.18])

def roundInsetClean():
    currentsel = mc.ls(sl=1,fl=1)
    if currentsel:
        geoSel = currentsel[0].split('.')[0]
        if geoSel:
            mc.delete(geoSel, ch=1)
    global insetFace
    global insetMesh
    if mc.objExists("insetOffsetNod*"):
        listNode = mc.ls("insetOffsetNod*")
        for s in listNode:
            getOldMesh = mc.listConnections((s + '.outputGeometry'), scn=True )
            try:
                getOldShape = mc.listConnections((getOldMesh[0] + '.outputGeometry'), scn=True )
                mc.delete(getOldShape, ch=1)
            except:
                mc.delete(getOldMesh, ch=1)
    
    cleanList = ('insetOffsetNod*','roundV','insetOffsetV','insetDataEdgeLoopListKeep','blendOffsetNode','tempLoopListKeep')
    for c in cleanList:
        if mc.objExists(c):
            mc.delete(c)    
                          
    mc.floatSliderGrp('rInsetV', e=1, v=0.01, min=-1, max= 1,fmx = 10, step=0.001)
    mc.floatSliderGrp('rBevelAngle', e = 1, en = 0, cw3=[60,40,0],  field=True, v=80, min=60, max= 90, fmn = 0, fmx = 180, step=0.1)
    mc.floatSliderGrp('rBevelRound', e=1 ,en=0, v=0, min=-1, max= 1, step=0.001)
    if mc.objExists('insetDataEdgeLoopListKeep'):
        mc.delete('insetDataEdgeLoopListKeep')
    if mc.objExists('cornerDisp'):
        mc.setAttr('cornerDisp.creaseLevel', 0)
        mc.delete('cornerDisp')          
    if insetFace:
        mc.select(insetFace)
        cmd = 'doMenuComponentSelectionExt("' + insetMesh + '", "facet", 0);'
        mel.eval(cmd)
        mc.select(insetFace)
    insetFace = ''
    insetMesh = ''
    mc.button('InsetButton',          e=1, en=1, bgc=[0.18,0.48,0.18])
    mc.button('reFineButton',         e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InnerCornerEvenButton',e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetRemoveButton',    e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetCleaneButton',    e=1, en=1, bgc=[0.48,0.18,0.18])
    mc.setToolTo('Move')
    # clean storeBevel Attr
    transformsNodeList = mc.ls(dag =1,type='transform',l=1)
    for l in transformsNodeList:
        anyUserAttr = mc.listAttr(l,userDefined=1)
        if anyUserAttr:
            for a in anyUserAttr:
                if a == 'storeBevelV':
                    if mc.attributeQuery(a, node = l, ex=True ):
                        mc.setAttr((l + "." + a), l=0)
                        mc.deleteAttr(l + "." + a)

def evenInnerCorner():
    global recordInnerCornerList
    mc.select(recordInnerCornerList)
    sortGrp = []
    sortGrp =  getEdgeRingGroup(recordInnerCornerList)
    if len(sortGrp) > 0:
        for g in sortGrp:
            if mc.objExists('tempEvenCurve'):
                mc.delete('tempEvenCurve')
            listVtx = vtxLoopOrder(g)
            mc.select(g)
            mc.polyToCurve(form=2, degree=1, conformToSmoothMeshPreview=1)
            mc.rename('tempEvenCurve')
            curveCVs =mc.ls('tempEvenCurve.cv[*]',fl=1)
            posCurve = mc.xform(curveCVs[0], a=1,ws=1, q=1, t=1)
            posEdge = mc.xform(listVtx[0], a=1,ws=1, q=1, t=1)
            if posCurve == posEdge:
                pass
            else:
                listVtx = listVtx[::-1]
            if len(curveCVs)>2:
                mc.rebuildCurve('tempEvenCurve',ch=1, rpo=1, rt=0, end=1, kr=0, kcp=0, kep=1, kt=0, s = 0 , d=1, tol=0)
                if len(curveCVs)< 4:
                    mc.delete( 'tempEvenCurve.cv[1]', 'tempEvenCurve.cv[3]')
                    curveCVs =mc.ls('tempEvenCurve.cv[*]',fl=1)
                posCurve = mc.xform(curveCVs[0], a=1,ws=1, q=1, t=1)
                posEdge = mc.xform(listVtx[0], a=1,ws=1, q=1, t=1)
                posEdge[0] = round(posEdge[0],3)
                posEdge[1] = round(posEdge[1],3)
                posEdge[2] = round(posEdge[2],3)
                posCurve[0] = round(posCurve[0],3)
                posCurve[1] = round(posCurve[1],3)
                posCurve[2] = round(posCurve[2],3)
            for i in range(len(curveCVs)):
                pos = mc.xform(curveCVs[i], a=1,ws=1, q=1, t=1)
                mc.xform(listVtx[i], a=1, ws=1, t = (pos[0],pos[1],pos[2]) )
            mc.delete('tempEvenCurve')
        mc.select('cornerDisp')
        cmd = 'doMenuComponentSelectionExt("' + insetMesh + '", "edge", 0);'
        mel.eval(cmd)
        mc.select(insetFace,add=1)
        mc.setToolTo('selectSuperContext')
        
  


def matchCorner(edgeLoop, getRoundV):
    global insetFace
    global insetInnerEdges
    global insetDataEdgeLoopList
    selLoopShort = edgeLoop
    toCV = mc.polyListComponentConversion(selLoopShort, tv=True)
    toEdge =mc.polyListComponentConversion(toCV, te=True)
    toEdge = mc.ls(toEdge,fl=1)
    toFace = mc.polyListComponentConversion(selLoopShort, tf=True)
    toFace = mc.ls(toFace,fl=1)
    toFace = list(set(toFace)-set(insetFace))
    toEdgeB = mc.polyListComponentConversion(toFace, te=True)
    toEdgeB = mc.ls(toEdgeB,fl=1)
    selLoopLong = list(set(toEdgeB)-set(toEdge))
    totalLengthA = 0
    for s in selLoopLong:
        intSelCV = mc.polyListComponentConversion(s, tv=True)
        intSelCV = mc.ls(intSelCV,fl=1)
        distanceX = distanceBetween(intSelCV[0],intSelCV[1])
        totalLengthA = totalLengthA + distanceX
    totalLengthB = 0
    for s in selLoopShort:
        intSelCV = mc.polyListComponentConversion(s, tv=True)
        intSelCV = mc.ls(intSelCV,fl=1)
        distanceX = distanceBetween(intSelCV[0],intSelCV[1])
        totalLengthB = totalLengthB + distanceX
    scaleV = totalLengthA/totalLengthB*getRoundV
    #mc.select(toDO)
    toDO = list(set(toEdge) - set(toEdgeB)-set(insetInnerEdges))
    toDO = toDO + selLoopShort
    toDO = list(set(toDO))
    if len(insetDataEdgeLoopList) == len(toDO):
        pass
    else:
        mc.sets(selLoopLong,forceElement="cornerDisp")
        pPoint,vList,cList = unBevelEdgeLoop(toDO)
        for v in vList:
            mc.scale(scaleV,scaleV,scaleV, v, cs=1, r=1, p= (pPoint[0],pPoint[1],pPoint[2]))

def distanceBetween(p1,p2):
    pA = mc.pointPosition(p1, w =1)
    pB = mc.pointPosition(p2, w =1)
    dist = math.sqrt( ((pA[0] - pB[0])**2)  + ((pA[1] - pB[1])**2)  + ((pA[2] - pB[2])**2) )
    return dist

def getEdgeRingGroup(selEdges):
    #selEdges = mc.ls(sl=1,fl=1)
    trans = selEdges[0].split(".")[0]
    e2vInfos = mc.polyInfo(selEdges, ev=True)
    e2vDict = {}
    fEdges = []
    for info in e2vInfos:
        evList = [ int(i) for i in re.findall('\\d+', info) ]
        e2vDict.update(dict([(evList[0], evList[1:])]))
    while True:
        try:
            startEdge, startVtxs = e2vDict.popitem()
        except:
            break
        edgesGrp = [startEdge]
        num = 0
        for vtx in startVtxs:
            curVtx = vtx
            while True:
                nextEdges = []
                for k in e2vDict:
                    if curVtx in e2vDict[k]:
                        nextEdges.append(k)
                if nextEdges:
                    if len(nextEdges) == 1:
                        if num == 0:
                            edgesGrp.append(nextEdges[0])
                        else:
                            edgesGrp.insert(0, nextEdges[0])
                        nextVtxs = e2vDict[nextEdges[0]]
                        curVtx = [ vtx for vtx in nextVtxs if vtx != curVtx ][0]
                        e2vDict.pop(nextEdges[0])
                    else:
                        break
                else:
                    break
            num += 1
        fEdges.append(edgesGrp)
    retEdges =[]
    for f in fEdges:
        collectList=[]
        for x in f:
            getCom= (trans +".e["+ str(x) +"]")
            collectList.append(getCom)
        retEdges.append(collectList)
    return retEdges


def unBevelEdgeLoop(edgelist):
    listVtx = vtxLoopOrder(edgelist)
    checkA = angleBetweenThreeP(listVtx[1],listVtx[0],listVtx[-1])
    angleA = math.degrees(checkA)
    checkB = angleBetweenThreeP(listVtx[-2],listVtx[-1],listVtx[0])
    angleB = math.degrees(checkB)
    angleC = 180 - angleA -angleB
    distanceC = distanceBetween(listVtx[0],listVtx[-1])
    distanceA = distanceC / math.sin(math.radians(angleC)) * math.sin(math.radians(angleA))
    distanceB = distanceC / math.sin(math.radians(angleC)) * math.sin(math.radians(angleB))
    oldDistA = distanceBetween(listVtx[-2],listVtx[-1])
    oldDistB = distanceBetween(listVtx[0],listVtx[1])
    scalarB = distanceB / oldDistB
    pA = mc.pointPosition(listVtx[0], w =1)
    pB = mc.pointPosition(listVtx[1], w =1)
    newP = [0,0,0]
    newP[0] = ((pB[0]-pA[0])*scalarB) + pA[0]
    newP[1] = ((pB[1]-pA[1])*scalarB) + pA[1]
    newP[2] = ((pB[2]-pA[2])*scalarB) + pA[2]
    listVtx = listVtx[1:-1]
    storeDist = []
    for l in listVtx:
        sotreXYZ = [0,0,0]
        p=mc.xform(l,q=True,t=True,ws=True)
        sotreXYZ[0] = (newP[0] -p[0])/100
        sotreXYZ[1] = (newP[1] -p[1])/100
        sotreXYZ[2] = (newP[2] -p[2])/100
        storeDist.append(sotreXYZ)
    return newP,listVtx,storeDist

def vtxLoopOrder(edgelist):
    selEdges = edgelist
    #selEdges = mc.ls(sl=1, fl=1)
    shapeNode = mc.listRelatives(selEdges[0], fullPath=True, parent=True)
    transformNode = mc.listRelatives(shapeNode[0], fullPath=True, parent=True)
    edgeNumberList = []
    for a in selEdges:
        checkNumber = a.split('.')[1].split('\n')[0].split(' ')
        for c in checkNumber:
            findNumber = ''.join([ n for n in c.split('|')[-1] if n.isdigit() ])
            if findNumber:
                edgeNumberList.append(findNumber)
    getNumber = []
    for s in selEdges:
        evlist = mc.polyInfo(s, ev=True)
        checkNumber = evlist[0].split(':')[1].split('\n')[0].split(' ')
        for c in checkNumber:
            findNumber = ''.join([ n for n in c.split('|')[-1] if n.isdigit() ])
            if findNumber:
                getNumber.append(findNumber)
    dup = set([ x for x in getNumber if getNumber.count(x) > 1 ])
    getHeadTail = list(set(getNumber) - dup)
    checkCircleState = 0
    if not getHeadTail:
        checkCircleState = 1
        getHeadTail.append(getNumber[0])
    vftOrder = []
    vftOrder.append(getHeadTail[0])
    count = 0
    while len(dup) > 0 and count < 3000:
        checkVtx = transformNode[0] + '.vtx[' + vftOrder[-1] + ']'
        velist = mc.polyInfo(checkVtx, ve=True)
        getNumber = []
        checkNumber = velist[0].split(':')[1].split('\n')[0].split(' ')
        for c in checkNumber:
            findNumber = ''.join([ n for n in c.split('|')[-1] if n.isdigit() ])
            if findNumber:
                getNumber.append(findNumber)
        findNextEdge = []
        for g in getNumber:
            if g in edgeNumberList:
                findNextEdge = g
        edgeNumberList.remove(findNextEdge)
        checkVtx = transformNode[0] + '.e[' + findNextEdge + ']'
        findVtx = mc.polyInfo(checkVtx, ev=True)
        getNumber = []
        checkNumber = findVtx[0].split(':')[1].split('\n')[0].split(' ')
        for c in checkNumber:
            findNumber = ''.join([ n for n in c.split('|')[-1] if n.isdigit() ])
            if findNumber:
                getNumber.append(findNumber)
        gotNextVtx = []
        for g in getNumber:
            if g in dup:
                gotNextVtx = g
        dup.remove(gotNextVtx)
        vftOrder.append(gotNextVtx)
        count += 1
    if checkCircleState == 0:
        vftOrder.append(getHeadTail[1])
    elif vftOrder[0] == vftOrder[1]:
        vftOrder = vftOrder[1:]
    elif vftOrder[0] == vftOrder[-1]:
        vftOrder = vftOrder[0:-1]
    finalList = []
    for v in vftOrder:
        finalList.append(transformNode[0] + '.vtx[' + v + ']')
    return (finalList)

def angleBetweenThreeP(pA, pB, pC):
    a = mc.pointPosition(pA, w =1)
    b = mc.pointPosition(pB, w =1)
    c = mc.pointPosition(pC, w =1)
    ba = [ aa-bb for aa,bb in zip(a,b) ]
    bc = [ cc-bb for cc,bb in zip(c,b) ]
    nba = math.sqrt ( sum ( (x**2.0 for x in ba) ) )
    ba = [ x/nba for x in ba ]
    nbc = math.sqrt ( sum ( (x**2.0 for x in bc) ) )
    bc = [ x/nbc for x in bc ]
    scalar = sum ( (aa*bb for aa,bb in zip(ba,bc)) )
    angle = math.acos(scalar)
    return angle

def getfaceArea(mesh,faceId):
    if mc.objectType(mesh) == 'transform':
        mesh = mc.listRelatives(mesh,s=True,ni=True,pa=True)[0]
    selectionList = OpenMaya.MSelectionList()
    OpenMaya.MGlobal.getSelectionListByName(mesh,selectionList)
    mDagPath = OpenMaya.MDagPath()
    selectionList.getDagPath(0,mDagPath)
    meshFaceIt = OpenMaya.MItMeshPolygon(mDagPath)
    if faceId != None:
        meshFaceUtil = OpenMaya.MScriptUtil()
        meshFacePtr = meshFaceUtil.asIntPtr()
        meshFaceIt.setIndex(faceId,meshFacePtr)
    faceArea = OpenMaya.MScriptUtil()
    faceArea.createFromDouble(0.0)
    faceAreaPtr = faceArea.asDoublePtr()
    meshFaceIt.getArea(faceAreaPtr)
    areaCheck =  OpenMaya.MScriptUtil(faceAreaPtr).asDouble()
    return areaCheck

def edgeLoopByAngle(selList):
    global edgeLoopOverLengthLib
    edgeLengthData = {}
    listVtx = vtxLoopOrder(selList)
    listVtx.append(listVtx[0])
    listVtx.append(listVtx[1])
    collectList = []
    for r in range(len(listVtx)-2):
        pA = mc.pointPosition(listVtx[r], w=True)
        pB = mc.pointPosition(listVtx[r+1], w=True)
        pC = mc.pointPosition(listVtx[r+2], w=True)
        direction_vectorA = [pA[i] - pB[i] for i in range(3)]
        lengthA = sum(y ** 2 for y in direction_vectorA) ** 0.5
        normalized_directionA = [y / lengthA for y in direction_vectorA]
        direction_vectorB = [pB[i] - pC[i] for i in range(3)]
        lengthB = sum(y ** 2 for y in direction_vectorB) ** 0.5
        normalized_directionB = [y / lengthB for y in direction_vectorB]
        dot_product = sum([normalized_directionA[z] * normalized_directionB[z] for z in range(3)])
        #checkAngle = abs(abs(dot_product) - 1.0)
        angle_degrees = math.degrees(math.acos(dot_product))
        if angle_degrees > 10:
            edgeFoundA = mc.polyListComponentConversion(listVtx[r], listVtx[r+1],fv=True, te=True, internal=True)
            distA = math.sqrt( ((pA[0] - pB[0])**2)  + ((pA[1] - pB[1])**2)  + ((pA[2] - pB[2])**2) )
            edgeFoundB = mc.polyListComponentConversion( listVtx[r+1],listVtx[r+2],fv=True, te=True, internal=True)
            distB = math.sqrt( ((pB[0] - pC[0])**2)  + ((pB[1] - pC[1])**2)  + ((pB[2] - pC[2])**2) )
            collectList = collectList + edgeFoundA + edgeFoundB
            edgeLengthData[edgeFoundA[0]] = distA
            edgeLengthData[edgeFoundB[0]] = distB
    
    if collectList:
        #avoid long edge 
        values = list(edgeLengthData.values())
        # Calculate the threshold for the top 20% and bottom 20%
        num_values = len(values)
        top_threshold = sorted(values)[int(0.95 * num_values)]
        bottom_threshold = sorted(values)[int(0.05 * num_values)]
        # Filter out values outside the range
        filtered_data = {key: value for key, value in edgeLengthData.items() if value >= bottom_threshold and value <= top_threshold}
        filtered_values = list(filtered_data.values())
        average_length = sum(filtered_values) / len(filtered_values)
        edgeLoopOverLengthLib = 2 * average_length
        overLength = [edge for edge, length in edgeLengthData.items() if length > edgeLoopOverLengthLib]
        collectList = list(set(collectList) - set(overLength))
        return collectList

def roundInsetRun():
    currentsel = mc.ls(sl=1,fl=1)
    if currentsel:
        geoSel = currentsel[0].split('.')[0]
        if geoSel:
            mc.delete(geoSel, ch=1)
    getRoundV = mc.floatSliderGrp('rBevelRound', q=1, v=1)
    if mc.objExists("insetOffsetNod*"):
        listNode = mc.ls("insetOffsetNod*")
        for s in listNode:
            getOldMesh = mc.listConnections((s + '.outputGeometry'), scn=True )
            try:
                getOldShape = mc.listConnections((getOldMesh[0] + '.outputGeometry'), scn=True )
                mc.delete(getOldShape, ch=1)
            except:
                mc.delete(getOldMesh, ch=1)
    if mc.objExists('insetOffsetNod*'):
        mc.delete('insetOffsetNod*')
    if mc.objExists('roundV'):
        mc.delete('roundV')
    if mc.objExists("insetOffsetV"):
        mc.delete('nsetOffsetV')
    if mc.objExists('insetDataEdgeLoopListKeep'):
        mc.delete('insetDataEdgeLoopListKeep')
    if mc.objExists('cornerDisp'):
        mc.setAttr("cornerDisp.creaseLevel", 0)
        mc.delete('cornerDisp*')
    global insetDataPP
    global insetMesh
    global insetInnerEdges
    global insetFace
    global insetDataEdgeLoopList
    global insetFaceArea
    global newLoop
    global recordInnerCornerList
    global edgeLoopAngleLib
    global edgeLoopOverLengthLib
    global updatedNewSelEdge
    edgeLoopOverLengthLib = []
    recordInnerCornerList = []
    newLoop = []
    insetDataEdgeLoopList = []
    insetDataPP = []
    insetMesh = ''
    insetFace = ''
    insetInnerEdges = []
    insetFaceArea = 0
    selComponent = mc.filterExpand(ex =1, sm =34)
    if selComponent:
        geo = mc.ls(hl=1)
        mc.makeIdentity(geo[0], apply=1, t=0, r=0, s=1, n=0, pn=1)
        insetMesh = geo[0]
        faceID = selComponent[0].split('[')[-1].split(']')[0]
        faceID = int(faceID)
        insetFaceArea = getfaceArea(insetMesh,faceID)
        edgeLoopCheck = mc.polyListComponentConversion(selComponent, te=True)
        edgeLoopCheck = mc.ls(edgeLoopCheck,fl=1)
        edgeLoopCheckInternal = mc.polyListComponentConversion(selComponent, te=True,internal=1)
        edgeLoopCheckInternal = mc.ls(edgeLoopCheckInternal,fl=1)
        tempCheck =[]
        if edgeLoopCheckInternal:
            tempCheck = list(set(edgeLoopCheck) -set(edgeLoopCheckInternal))
        else:
            tempCheck = edgeLoopCheck
        insetDataEdgeLoopList = tempCheck
        mc.sets(insetDataEdgeLoopList, name= 'insetDataEdgeLoopListKeep', text='insetDataEdgeLoopListKeep')
        mc.setAttr('insetDataEdgeLoopListKeep.hiddenInOutliner', 1)
        if not mc.attributeQuery('storeBevelV', node = geo[0], ex=True ):
            mc.addAttr(geo[0], ln='storeBevelV')
        mc.setAttr((insetMesh + '.storeBevelV'), 0.01)
        mc.polyExtrudeFacet(selComponent,constructionHistory=1, keepFacesTogether=1 ,divisions=1, twist=0, taper=1, offset= 0.01, thickness=0, smoothingAngle=30)
        insetFace = mc.ls(sl=1,fl=1)
        if 'Shape' in insetFace[0]:
            insetFace = insetFace[1:]
        newLoop = mc.polyListComponentConversion(insetFace,te=True)
        newLoop = mc.ls(newLoop,fl=1)
        newLoopInternal = mc.polyListComponentConversion(insetFace, te=True,internal=1)
        newLoopInternal = mc.ls(newLoopInternal,fl=1)
        newEdgeLoopCheck = []
        if newLoopInternal:
            newEdgeLoopCheck = list(set(newLoop) -set(newLoopInternal))
        else:
            newEdgeLoopCheck = newLoop
        mc.select(cl=1)
        findCorner = []
        newLoop = newEdgeLoopCheck
        checkEdgeRingGrp =  getEdgeRingGroup(newLoop)
        cornerLoopCollect = []
        for c in checkEdgeRingGrp:
            getList = edgeLoopByAngle(c)
            if getList:
                cornerLoopCollect = cornerLoopCollect + getList
        cornerLoop = cornerLoopCollect
        recordInnerCornerList = cornerLoop
        if mc.objExists('tempLoopListKeep'):
            updatedNewSelEdge = mc.sets('tempLoopListKeep',q=1)
            mc.select(updatedNewSelEdge)
            mc.ConvertSelectionToFaces()
            mc.ConvertSelectionToEdgePerimeter()
            tempCheckList = mc.ls(sl=1,fl=1)
            newCorner = list(set(newLoop)&set(tempCheckList))
            cornerLoop = newCorner
            mc.delete('tempLoopListKeep')
        insetInnerEdges = mc.polyListComponentConversion(insetFace, te=True,internal=True)
        insetInnerEdges = mc.ls(insetInnerEdges,fl=1)
        if cornerLoop:
            mc.createNode('creaseSet')
            mc.rename('cornerDisp')
            mc.setAttr("cornerDisp.creaseLevel", 1)
            mc.setAttr('cornerDisp.hiddenInOutliner', 1)
            #mc.select(cornerLoop)
            cornerLoopVtx = mc.polyListComponentConversion(cornerLoop,tv = True)
            cornerLoopVtx = mc.ls(cornerLoopVtx,fl=1)
            sortGrp = []
            sortGrp =  getEdgeRingGroup(cornerLoop)
            if len(sortGrp) > 0:# need a method to check loop number = protect corner number
            ################ BUG #######################  
                for g in sortGrp:
                    matchCorner(g, 1) 
                point_positions = {}
                for n in cornerLoopVtx:
                    vertex_position = mc.pointPosition(n, w=True)
                    point_positions[n] = vertex_position
                
                for g in sortGrp:
                    matchCorner(g, 1.3)
                newRoundMesh = mc.duplicate(insetMesh, rr=1)
                mc.rename(newRoundMesh, 'roundV')

                for point_name, new_position in point_positions.items():
                    mc.xform(point_name, translation=new_position, worldSpace=True)

            ##################################################################
                innerCVList = mc.polyListComponentConversion(cornerLoop, tv=True)
                innerCVList = mc.ls(innerCVList,fl=1)
                edgeBorderFaceA = mc.polyListComponentConversion(newLoop,tf = True)
                edgeBorderFaceA = mc.ls(edgeBorderFaceA,fl=1)
                insetDataEdgeLoopList = mc.sets("insetDataEdgeLoopListKeep", q=True)
                edgeBorderFaceB = mc.polyListComponentConversion(insetDataEdgeLoopList,tf = True)
                edgeBorderFaceB = mc.ls(edgeBorderFaceB,fl=1)
                setA = set(edgeBorderFaceA)
                setB = set(edgeBorderFaceB)
                edgeBorderFace = list(setA.intersection(setB))
                findRingList =mc.polyListComponentConversion(edgeBorderFace, te=True,internal=True)
                loopRingList  = mc.ls(findRingList,fl=1)
                insetDataPP = []
                moveP = []
                baseP = []
                checkCV = mc.polyListComponentConversion(loopRingList[0], tv=True)
                checkCV = mc.ls(checkCV,fl=1)
                bevelDistance = distanceBetween(checkCV[0],checkCV[-1])
                for r in loopRingList:
                    checkCV = mc.polyListComponentConversion(r, tv=True)
                    checkCV = mc.ls(checkCV,fl=1)
                    if checkCV[0] in innerCVList:
                        moveP = checkCV[0]
                        baseP = checkCV[1]
                    else:
                        moveP = checkCV[1]
                        baseP = checkCV[0]
                    basePPos = mc.pointPosition(baseP, w =1)
                    movePPos = mc.pointPosition(moveP, w =1)
                    dataCollect = [moveP,basePPos,movePPos]
                    insetDataPP.append(dataCollect)
                newMesh = mc.duplicate(insetMesh, rr=1)
                mc.rename(newMesh,'insetOffsetV')
                refBevelV = math.sqrt(insetFaceArea) *4
                for v in range(len(insetDataPP)):
                    currentPos = mc.pointPosition(insetDataPP[v][0], w =1)
                    posX = ((currentPos[0] - insetDataPP[v][1][0])*(refBevelV))+ insetDataPP[v][1][0]
                    posY = ((currentPos[1] - insetDataPP[v][1][1])*(refBevelV))+ insetDataPP[v][1][1]
                    posZ = ((currentPos[2] - insetDataPP[v][1][2])*(refBevelV))+ insetDataPP[v][1][2]
                    mc.move(posX, posY, posZ, insetDataPP[v][0].replace(insetMesh, 'insetOffsetV'), a =True, ws=True)
                #mc.delete(insetMesh, ch=1)
                blendName = mc.blendShape('insetOffsetV','roundV', insetMesh)
                mc.delete('insetOffsetV','roundV')
                mc.rename(blendName, 'insetOffsetNode')
                mc.setAttr("insetOffsetNode.envelope", 2)
                if mc.objExists('blendOffsetNode') == 0:
                    mc.group(em= 1, n='blendOffsetNode')
                    mc.addAttr('blendOffsetNode', longName='offset', attributeType='double', defaultValue=0)
                    mc.setAttr('blendOffsetNode.offset', keyable=True)
                    mc.setAttr('blendOffsetNode.hiddenInOutliner', 1)
                    mc.connectControl( 'rInsetV', 'blendOffsetNode.offset' )
                mc.connectAttr('blendOffsetNode.offset', 'insetOffsetNode.insetOffsetV', force=True)
                mc.connectControl( 'rBevelRound', 'insetOffsetNode.roundV' )
                mc.floatSliderGrp('rBevelAngle',e=1, en=0)
                mc.floatSliderGrp('rBevelRound', e=1, en=1, v=0)
                mc.button('InsetButton',e=1, en = 0, bgc=[0.18,0.18,0.18])
                mc.button('reFineButton',e=1, en = 1,bgc=[0.28,0.18,0.38])
                mc.button('InsetRemoveButton',e=1, en = 1,bgc=[0.28,0.18,0.38])
                mc.button('InsetCleaneButton',e=1, en = 1)
                mc.button('InnerCornerEvenButton',e=1, en = 1,bgc=[0.28,0.18,0.38])
                mc.select(cl=1)
                mc.select('cornerDisp')
                cmd = 'doMenuComponentSelectionExt("' + insetMesh + '", "edge", 0);'
                mel.eval(cmd)
                mc.select(insetFace,add=1)
        outliner_editor = 'outlinerPanel1'
        mc.outlinerEditor(outliner_editor,e=1,refresh=True)

def reFineSwtich():
    mc.floatSliderGrp('rBevelAngle',e=1, en = 1)
    mc.floatSliderGrp('rInsetV',e=1, en = 0)
    mc.button('InsetButton',            e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('reFineButton',l='update',e=1, en=1, bgc=[0.18,0.48,0.18], c='reFineMySelect()')
    mc.button('InnerCornerEvenButton',  e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetRemoveButton',      e=1, en=0, bgc=[0.18,0.18,0.18])
    mc.button('InsetCleaneButton',      e=1, en=1, bgc=[0.48,0.18,0.18])
    reviewProtectCorner()
    edgeLoopByAngleUpdate()
    rBevelAngleUpdate()
    mc.select('cornerDisp')
    mc.setAttr('cornerDisp.creaseLevel', 1)
    mc.scriptJob (event = ["SelectionChanged", updateSelToCrease]) 
    mc.scriptJob(uiDeleted=["RoundInsetUI", RoundInsetScriptJobClean])

def edgeLoopByAngleUpdate():
    global insetDataEdgeLoopList
    global edgeLoopAngleLib
    global edgeLoopOverLengthLib
    insetDataEdgeLoopList = mc.sets("insetDataEdgeLoopListKeep", q=True)
    edgeLoopAngleLib = {}
    sortGrp =  getEdgeRingGroup(insetDataEdgeLoopList)
    for s in sortGrp:
        listVtx = vtxLoopOrder(s)
        listVtx.append(listVtx[0])
        listVtx.append(listVtx[1])
        for r in range(len(listVtx)-2):
            pA = mc.pointPosition(listVtx[r], w=True)
            pB = mc.pointPosition(listVtx[r+1], w=True)
            pC = mc.pointPosition(listVtx[r+2], w=True)
            edgeFoundA = mc.polyListComponentConversion(listVtx[r], listVtx[r+1],fv=True, te=True, internal=True)
            distA = math.sqrt( ((pA[0] - pB[0])**2)  + ((pA[1] - pB[1])**2)  + ((pA[2] - pB[2])**2) )
            edgeFoundB = mc.polyListComponentConversion( listVtx[r+1],listVtx[r+2],fv=True, te=True, internal=True)
            distB = math.sqrt( ((pB[0] - pC[0])**2)  + ((pB[1] - pC[1])**2)  + ((pB[2] - pC[2])**2) )
            direction_vectorA = [pA[i] - pB[i] for i in range(3)]
            lengthA = sum(y ** 2 for y in direction_vectorA) ** 0.5
            normalized_directionA = [y / lengthA for y in direction_vectorA]
            direction_vectorB = [pB[i] - pC[i] for i in range(3)]
            lengthB = sum(y ** 2 for y in direction_vectorB) ** 0.5
            normalized_directionB = [y / lengthB for y in direction_vectorB]
            dot_product = sum([normalized_directionA[z] * normalized_directionB[z] for z in range(3)])
            angle_degrees = math.degrees(math.acos(dot_product))
            rounded_angle = round(angle_degrees, 4) + ((r+1)*0.0001)
            edgeFound = []
            edgeFound = [edgeFoundA[0],edgeFoundB[0]]
            if distA > edgeLoopOverLengthLib*2:
                edgeFound.remove(edgeFoundA[0])
            if distB > edgeLoopOverLengthLib*2:
                edgeFound.remove(edgeFoundB[0])
            if edgeFound:
                edgeLoopAngleLib[edgeFound[0]] =  rounded_angle


def reviewProtectCorner():
    global insetFace
    global insetMesh
    shape_node = mc.listRelatives(insetMesh, shapes=True) 
    source_shape = shape_node[-1]
    destination_shape = shape_node[0]
    if insetFace:
        history_nodes = mc.listHistory(insetMesh)
        delList = ["polyExtrudeFace1", "polyCrease1", "insetOffsetNod*"]
        for d in delList:
            if mc.objExists(d):
                mc.delete(d)
    mc.select(cl=1)


def rBevelAngleUpdate():
    currentList = mc.ls(sl=1,fl=1)
    global edgeLoopAngleLib
    checkListAA = []
    newV = mc.floatSliderGrp('rBevelAngle', q=1 ,v=1)
    toCheck = 90 - newV
    overLength = [edge for edge, value in edgeLoopAngleLib.items() if value > toCheck]
    newList = list(set(overLength))
    if currentList != newList:
        mc.select(newList,r=1)
        mc.sets(clear="cornerDisp")
        mc.sets(newList,forceElement="cornerDisp")


def updateSelToCrease():
    updateList =  mc.ls(sl=1, fl=1)
    mc.sets(clear="cornerDisp")
    mc.sets(updateList,forceElement="cornerDisp")

def RoundInsetScriptJobClean():
    foundError = 1
    while foundError > 0:
        jobs = mc.scriptJob( listJobs=True )    
        foundError = 0
        for j in jobs:
            if "updateSelTo" in j:
                jID = j.split(':')[0]
                try:
                    mc.scriptJob (kill = int(jID))
                except:
                    foundError = 1

def reFineMySelect():
    updatedNewSelEdge = mc.filterExpand(ex =1, sm =32)
    mc.sets(updatedNewSelEdge, name= 'tempLoopListKeep', text='tempLoopListKeep')
    mc.setAttr('tempLoopListKeep.hiddenInOutliner', 0)
    RoundInsetScriptJobClean()
    global insetFace
    global insetMesh
    global insetDataEdgeLoopList
    insetDataEdgeLoopList = []
    getRoundV = mc.floatSliderGrp('rBevelRound', q=1, v=1)
    getInsetV = mc.floatSliderGrp('rInsetV', q=1, v=1)
    shape_node = mc.listRelatives(insetMesh, shapes=True) 
    source_shape = shape_node[-1]
    destination_shape = shape_node[0]
    if insetFace:
        history_nodes = mc.listHistory(insetMesh)
        delList = ["polyExtrudeFace1", "polyCrease1", "insetOffsetNod*"]
        for d in delList:
            if mc.objExists(d):
                mc.delete(d)
        mc.select(insetFace)
    if mc.objExists('insetDataEdgeLoopListKeep'):
        mc.delete('insetDataEdgeLoopListKeep')
    if mc.objExists('cornerDisp'):
        mc.setAttr('cornerDisp.creaseLevel', 0)
        mc.delete('cornerDisp')
    roundInsetRun()
    mc.setAttr('blendOffsetNode.offset', getInsetV)
    #mc.setAttr('insetOffsetNode.roundV', getRoundV)
    #mc.select('cornerDisp')
    cmd = 'doMenuComponentSelectionExt("' + insetMesh + '", "edge", 0);'
    mel.eval(cmd)
    mc.select(insetFace,add=1)
    mc.setToolTo('selectSuperContext')
    mc.button('InsetButton',e=1, en = 0, bgc=[0.18,0.18,0.18])
    mc.button('reFineButton',l='Refine',e=1, en = 1,c='reFineSwtich()',bgc=[0.28,0.18,0.38])
    mc.button('InsetRemoveButton',e=1, en = 1,bgc=[0.28,0.18,0.38])
    mc.button('InsetCleaneButton',e=1, en = 1)
    mc.button('InnerCornerEvenButton',e=1, en = 1,bgc=[0.28,0.18,0.38])
    mc.floatSliderGrp('rBevelAngle',e=1, en=0)
    mc.floatSliderGrp('rInsetV',e=1, en = 1)


roundInset()

