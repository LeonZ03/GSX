"""Front cheek decks. Control coordinates in mm in the bike frame.

Three welded patches per side model one pressed lip. Two independent fold
directions let the transverse leading edge end at a distinct outer corner.
The lamp, cowl cage, indicator holes and livery shader stay live.
"""
from detail_tools_r70 import *
from owner_shell_r68 import Skin

def front():
    wing=O['R68_NoseShoulder']
    main=O['Body_SideFairing']
    floor=O['R68_DuctFloor']
    assert len(wing.data.vertices)==140 and len(main.data.vertices)==363
    original=vec([v.co for v in wing.data.vertices]).reshape(14,10,3)*1000
    # Between the turn indicator and the headlight: inboard rail (follows
    # the plastic nose), outboard arris, and the bottom of the outboard wall.
    ctrl=[
      (198,600,742, 236,600,727.6, 232,600,715.7),
      (171,653,731, 225,644,711.7, 224,644,702.8),
      (147,700,717, 216,677,696.5, 215,677,689.7),
      (130,732,701.5, 210,697,687.2, 209.2,697,681),
      (117,751,690.8, 207.4,706,684, 206.6,706,677.7),
      (111,759,686.1, 206,710,682.7, 205.5,710,676.7),
      (108.7,763,683.9, 205.6,711.6,682.4, 205.1,711.6,676.4),
      (107.7,765,683.5, 205.4,712.4,682.3, 204.9,712.4,676.3)]
    u=[0,.055,.155,.37,.62,.83,.955,1]
    deck=[];wall=[]
    # Retain the two short ridges on the flanks aft of the turn signal.
    for i in range(6):
        old=original[i]
        deck.append(vec([np.array([np.interp(t,[0,.08,.38,.79,.95,1],q) for q in old[:6].T]) for t in u]))
        wall.append(old[5:])
    for i,row in enumerate(vec(ctrl).reshape(-1,3,3)):
        a,b,c=row
        # A concave channel, fading to a nearly straight highlight at its rim.
        depth=[2.6,4.7,4.9,3.6,1.95,.7,.27,.1][i]
        a+=vec([-4+3.76*smooth((i-4)/2.7),1.6,.36])*smooth(i/3)
        b[2]+=2.2*smooth(i/3)
        c[2]+=1.05*smooth(i/3)
        rail=[]
        for t in u:
            q=lerp(a,b,t)
            q[2]-=depth*math.sin(t*math.pi)**.86
            q[1]+=2.2*smooth(i/6)*math.sin(t*math.pi)
            rail.append(q)
        deck.append(vec(rail))
        wall.append(vec([b,lerp(b,c,.15)+[.32,0,0],lerp(b,c,.63)+[.32,0,0],lerp(b,c,.9),c]))
    # Perpendicular front return shares its complete mitre with the side.
    end=[]
    for j,t in enumerate(u):
        a=deck[-1][j]
        b=a+vec([-.26,.04,-(5.67+1.48*t)])
        col=vec([a,lerp(a,b,.15)+[.18,.32,0],lerp(a,b,.63)+[.12,.32,0],lerp(a,b,.9),b])
        end.append(col)
    end[-1]=wall[-1]
    mesh=Skin()
    mesh.grid(deck,{1:.17,6:.18,7:.64},{1:.25,12:.23,13:.68})
    mesh.grid(wall,{0:.64,3:.17},{13:.61})
    mesh.grid(end,{0:.68,3:.17},{7:.61})
    mesh.put(wing.name,1.52,3,edge=.64)
    wing.modifiers['R68_Wall'].material_offset=1
    wing['moulding']='IMG 61/62/63/66/69/72. Transverse return, longitudinal fold and recessed face.'
    # Recut the very front of the underlying painted panel to fit the new
    # corner. Preserve both ends of the running edge below it and the bores.
    def rail_set(i,a,b,camber):
        for j,t in enumerate([0,.018,.065,.23,.49,.70,.84,.91,.96,.99,1]):
            p=lerp(a,b,t)
            p[0]+=camber*(.93*math.sin(math.pi*t)+.28*math.sin(2*math.pi*t))
            main.data.vertices[i*11+j].co=Vector(p*.001)
    rail_set(19,[220.6,658,695.2],[212,640.9,640.6],3.45)
    rail_set(20,[210.6,693,681.4],[205,690,661.5],2.3)
    rail_set(21,[204.15,710.8,675.3],[199,703,665.6],1.2)
    rail_set(22,[194,716,675.5],[187,704.9,667.95],.9)
    rail_set(23,[149,741.2,675.65],[145,726.9,670.7],.4)
    rail_set(24,[113.8,759.8,676.1],[115,747.9,671.25],.12)
    for f in main.data.polygons:
        if all(21*11<=i<25*11 for i in f.vertices):f.material_index=1
    main.data.update()
    # Tuck the black underside behind the new return. Avoid any visible
    # blue strip below the transverse edge when seen from the front.
    rows=[
      ([161.8,630,715.7],[213,630,688.5]),
      ([142.3,678.5,706.6],[203,676,677]),
      ([124,711,692],[182,698,668.6]),
      ([116,724,685],[160,709,668.6]),
      ([109,738,680.1],[141,722,668.8]),
      ([107.6,751,676.2],[123,739,670.2])]
    for i,(a,b) in enumerate(rows,10):
        for j,t in enumerate([0,.09,.32,.66,.91,1]):
            p=lerp(a,b,t)
            p-=(1-.84*smooth((i-11)/4))*vec([0,0,1])*[0,4,7,6,1,0][j]
            floor.data.vertices[i*6+j].co=Vector(p*.001)
    floor.data.update()
    # Inner lap behind the running seam, attached to the return. The thin
    # painted edge has a shadow line above the livery, with no view through.
    for e,side in ((-1,'L'),(1,'R')):
        sections=[]
        for x,y,z,d in [(231.8,591,716.8,7),
                (232,600,715.7,9),(224,644,702.8,8),(215,677,689.7,7),(209.2,697,681,5),(207,704,678,3)]:
            sections.append([(e*(x+a),y,z+h) for a,h in [
                (1.37,2.7),(1.32,1.7),(-4.6,1.1),(-6,-d),(-7.1,-d),(-6,1.95),(-5.3,2.7)]])
        loft('R74_InnerLap_'+side,MA['COL_R72_WheelWell'],sections,.19,False)
    bpy.context.view_layer.update()
